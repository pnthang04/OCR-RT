from __future__ import annotations

import json
import importlib.util
import math
import os
import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from types import MethodType
from typing import Any, Iterable

import torch
import torch.nn.functional as F
import torchvision.transforms as T
import yaml
from PIL import Image
from torch.nn.utils.rnn import pad_sequence
from torch.utils.checkpoint import checkpoint
from transformers import AutoModel, AutoTokenizer

PROMPT = (
    "Hãy nhận dạng và chép lại chính xác toàn bộ văn bản xuất hiện trong tài liệu này. "
    "Giữ nguyên nội dung, dấu câu, chữ số và xuống dòng. Không giải thích thêm."
)
IGNORE_INDEX = -100
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


def read_config(path: str | Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def resolve_dtype(bf16: Any = "auto", fp16: Any = "auto") -> torch.dtype:
    if torch.cuda.is_available():
        bf16_ok = torch.cuda.is_bf16_supported()
        if bf16 is True or (bf16 == "auto" and bf16_ok):
            return torch.bfloat16
        if fp16 is True or fp16 == "auto":
            return torch.float16
    return torch.float32


def _vision_sdpa_attention(self, x: torch.Tensor) -> torch.Tensor:
    batch, tokens, width = x.shape
    qkv = self.qkv(x).reshape(batch, tokens, 3, self.num_heads, width // self.num_heads)
    query, key, value = qkv.permute(2, 0, 3, 1, 4).unbind(0)
    x = F.scaled_dot_product_attention(
        query, key, value, dropout_p=self.attn_drop.p if self.training else 0.0
    )
    return self.proj_drop(self.proj(x.transpose(1, 2).reshape(batch, tokens, width)))


def use_vision_sdpa(vision_model) -> None:
    """Thay ``_naive_attn`` của InternViT, vốn giữ ma trận 1025x1025 mỗi head, mỗi lớp cho backward."""
    for layer in vision_model.encoder.layers:
        if not layer.attn.qk_normalization:
            layer.attn._naive_attn = MethodType(_vision_sdpa_attention, layer.attn)


def load_model_and_tokenizer(
    model_name: str,
    dtype: torch.dtype,
    use_flash_attention: bool = True,
    attn_implementation: str | None = None,
    **kwargs: Any,
):
    token = os.getenv("HF_TOKEN") or None
    tokenizer = AutoTokenizer.from_pretrained(
        model_name, trust_remote_code=True, token=token, use_fast=False
    )
    tokenizer.pad_token = tokenizer.pad_token or tokenizer.eos_token
    load_kwargs = dict(
        # Vintern remote code calls Tensor.item() during __init__, which is incompatible
        # with the meta tensors used by low_cpu_mem_usage in Transformers 5.x.
        trust_remote_code=True, token=token, torch_dtype=dtype, low_cpu_mem_usage=False, **kwargs
    )
    flash_installed = importlib.util.find_spec("flash_attn") is not None
    if use_flash_attention and torch.cuda.is_available() and flash_installed:
        try:
            model = AutoModel.from_pretrained(model_name, use_flash_attn=True, **load_kwargs)
            return model, tokenizer, "flash_attention_2"
        except (ImportError, RuntimeError, ValueError) as exc:
            print(f"FlashAttention 2 không khả dụng ({exc}); dùng attention mặc định.")
    elif use_flash_attention and torch.cuda.is_available():
        print("FlashAttention 2 chưa được cài; dùng attention mặc định.")
    model = AutoModel.from_pretrained(model_name, use_flash_attn=False, **load_kwargs)
    if attn_implementation:
        # Remote code ép LLM về eager trong __init__; Qwen2 đọc lại config này ở mỗi forward.
        model.language_model.config._attn_implementation = attn_implementation
        if attn_implementation == "sdpa":
            use_vision_sdpa(model.vision_model)
        return model, tokenizer, attn_implementation
    return model, tokenizer, "default"


def _closest_ratio(ratio: float, ratios: Iterable[tuple[int, int]], width: int, height: int, size: int):
    best, best_diff = (1, 1), math.inf
    for candidate in ratios:
        diff = abs(ratio - candidate[0] / candidate[1])
        if diff < best_diff or (
            diff == best_diff and width * height > 0.5 * size * size * candidate[0] * candidate[1]
        ):
            best, best_diff = candidate, diff
    return best


def dynamic_preprocess(image: Image.Image, size: int = 448, max_patches: int = 4) -> list[Image.Image]:
    """InternVL dynamic tiling, including its global thumbnail."""
    width, height = image.size
    ratios = sorted(
        {(i, j) for n in range(1, max_patches + 1) for i in range(1, n + 1)
         for j in range(1, n + 1) if 1 <= i * j <= max_patches},
        key=lambda pair: pair[0] * pair[1],
    )
    columns, rows = _closest_ratio(width / height, ratios, width, height, size)
    resized = image.resize((columns * size, rows * size), Image.Resampling.BICUBIC)
    tiles = [
        resized.crop(((i % columns) * size, (i // columns) * size,
                      (i % columns + 1) * size, (i // columns + 1) * size))
        for i in range(columns * rows)
    ]
    if len(tiles) > 1:
        tiles.append(image.resize((size, size), Image.Resampling.BICUBIC))
    return tiles


_IMAGE_TRANSFORM = T.Compose([
    T.Lambda(lambda image: image.convert("RGB")),
    T.ToTensor(),
    T.Normalize(IMAGENET_MEAN, IMAGENET_STD),
])


def load_pixels(path: str | Path, image_size: int = 448, max_patches: int = 4) -> torch.Tensor:
    with Image.open(path) as image:
        tiles = dynamic_preprocess(image.convert("RGB"), image_size, max_patches)
    return torch.stack([_IMAGE_TRANSFORM(tile) for tile in tiles])


def build_prompt(model, patch_count: int) -> str:
    """Prompt giống hệt ``model.chat()`` (template Hermes-2: không có newline sau <|im_end|>)."""
    image_tokens = "<img>" + "<IMG_CONTEXT>" * (model.num_image_token * patch_count) + "</img>"
    system_prompt = getattr(model, "system_message", None)
    system = f"<|im_start|>system\n{system_prompt}<|im_end|>" if system_prompt else ""
    return f"{system}<|im_start|>user\n{image_tokens}\n{PROMPT}<|im_end|><|im_start|>assistant\n"


def encode_sample(tokenizer, model, text: str, patch_count: int, max_length: int):
    """Loss chỉ tính trên câu trả lời và <|im_end|> kết thúc câu trả lời."""
    prompt_ids = tokenizer(build_prompt(model, patch_count), add_special_tokens=False).input_ids
    answer_ids = tokenizer(f"{text}<|im_end|>", add_special_tokens=False).input_ids
    input_ids = prompt_ids + answer_ids
    labels = [IGNORE_INDEX] * len(prompt_ids) + answer_ids
    return (
        torch.tensor(input_ids[:max_length], dtype=torch.long),
        torch.tensor(labels[:max_length], dtype=torch.long),
    )


def answer_token_loss(lm_head, hidden, labels, chunk_size: int = 1024) -> torch.Tensor:
    """Cross entropy (đã shift) chỉ ở token có nhãn, theo chunk để logits 151k từ không chiếm VRAM."""
    targets = labels[:, 1:]
    mask = targets != IGNORE_INDEX
    hidden, targets = hidden[:, :-1][mask], targets[mask]

    def chunk_loss(states, chunk_targets):
        return F.cross_entropy(lm_head(states).float(), chunk_targets, reduction="sum")

    total = hidden.sum() * 0.0
    for states, chunk_targets in zip(hidden.split(chunk_size), targets.split(chunk_size)):
        total = total + checkpoint(chunk_loss, states, chunk_targets, use_reentrant=False)
    return total / max(1, len(targets))


def use_answer_only_loss(model) -> None:
    """Thay forward khi train: cùng loss với remote code nhưng bỏ logits của token ảnh và prompt."""

    def forward(pixel_values, input_ids, attention_mask=None, image_flags=None, labels=None):
        embeds = model.language_model.get_input_embeddings()(input_ids)
        selected = input_ids == model.img_context_token_id
        visual = model.extract_feature(pixel_values)
        visual = visual.reshape(-1, embeds.shape[-1]).to(embeds.dtype)
        if int(selected.sum()) != len(visual):
            raise ValueError(f"{int(selected.sum())} token ảnh nhưng có {len(visual)} visual embedding.")
        embeds = embeds.masked_scatter(selected.unsqueeze(-1), visual)
        hidden = model.language_model.model(
            inputs_embeds=embeds, attention_mask=attention_mask, use_cache=False
        ).last_hidden_state
        return {"loss": answer_token_loss(model.language_model.lm_head, hidden, labels)}

    model.forward = forward


@torch.inference_mode()
def generate_batch(model, tokenizer, pixel_list: list[torch.Tensor], max_new_tokens: int) -> list[str]:
    """Sinh văn bản theo batch với left padding; cùng prompt và hậu xử lý như ``model.chat()``."""
    prompts = [
        tokenizer(build_prompt(model, len(pixels)), add_special_tokens=False).input_ids
        for pixels in pixel_list
    ]
    width = max(map(len, prompts))
    pad_id = tokenizer.pad_token_id
    input_ids = torch.tensor([[pad_id] * (width - len(ids)) + ids for ids in prompts])
    attention_mask = torch.tensor([[0] * (width - len(ids)) + [1] * len(ids) for ids in prompts])
    parameter = next(model.parameters())
    model.img_context_token_id = tokenizer.convert_tokens_to_ids("<IMG_CONTEXT>")
    output = model.generate(
        pixel_values=torch.cat(pixel_list).to(device=parameter.device, dtype=parameter.dtype),
        input_ids=input_ids.to(parameter.device),
        attention_mask=attention_mask.to(parameter.device),
        max_new_tokens=max_new_tokens,
        do_sample=False,
        eos_token_id=tokenizer.convert_tokens_to_ids("<|im_end|>"),
        pad_token_id=pad_id,
    )
    return [text.strip() for text in tokenizer.batch_decode(output, skip_special_tokens=True)]


_REDACTED_EMAIL = re.compile(r"@example\.(?:com|org|net)")


def shifted_label_flags(rows: list[dict[str, Any]]) -> list[bool]:
    """Đánh dấu trang có nhãn lệch khỏi ảnh.

    meddiesOCR cắt văn bản theo offset trang của bản gốc, nhưng email trong văn bản đã bị thay
    bằng địa chỉ example.com có độ dài khác. Từ email đầu tiên trở đi, nhãn của mọi trang trong
    cùng tài liệu bị trượt sang trang bên cạnh. ``rows`` phải chứa đủ các trang của mỗi tài liệu.
    """
    pages = defaultdict(list)
    for index, row in enumerate(rows):
        pages[row.get("doc_id") or row["image_path"]].append(index)
    flags = [False] * len(rows)
    for indices in pages.values():
        shifted = False
        for index in sorted(indices, key=lambda i: rows[i].get("page_number", 0)):
            shifted = shifted or bool(_REDACTED_EMAIL.search(rows[index]["text"]))
            flags[index] = shifted
    return flags


class OCRDataset(torch.utils.data.Dataset):
    def __init__(self, file: str | Path, tokenizer, model, max_length=4096, image_size=448, max_patches=4,
                 skip_shifted_labels=False):
        self.base = Path(file).resolve().parent
        with open(file, encoding="utf-8") as handle:
            rows = [json.loads(line) for line in handle if line.strip()]
        self.shifted = shifted_label_flags(rows)
        if skip_shifted_labels:
            rows = [row for row, shifted in zip(rows, self.shifted) if not shifted]
            self.shifted = [False] * len(rows)
        self.rows = rows
        self.tokenizer, self.model = tokenizer, model
        self.max_length, self.image_size, self.max_patches = max_length, image_size, max_patches

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        row = self.rows[index]
        image_path = Path(row["image_path"])
        if not image_path.is_absolute():
            image_path = self.base / image_path
        pixels = load_pixels(image_path, self.image_size, self.max_patches)
        input_ids, labels = encode_sample(
            self.tokenizer, self.model, row["text"], len(pixels), self.max_length
        )
        return {"pixel_values": pixels, "input_ids": input_ids, "labels": labels, "row": row}


@dataclass
class OCRCollator:
    pad_token_id: int

    def __call__(self, features):
        input_ids = pad_sequence(
            [item["input_ids"] for item in features], batch_first=True, padding_value=self.pad_token_id
        )
        labels = pad_sequence(
            [item["labels"] for item in features], batch_first=True, padding_value=IGNORE_INDEX
        )
        pixels = torch.cat([item["pixel_values"] for item in features])
        return {
            "pixel_values": pixels,
            "input_ids": input_ids,
            "labels": labels,
            # Suy từ độ dài thật, không từ pad id: pad token cũng có thể xuất hiện trong nội dung.
            "attention_mask": pad_sequence(
                [torch.ones(len(item["input_ids"]), dtype=torch.bool) for item in features],
                batch_first=True, padding_value=False,
            ),
            "image_flags": torch.ones((len(pixels), 1), dtype=torch.long),
        }


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def edit_distance(a, b) -> int:
    previous = list(range(len(b) + 1))
    for i, left in enumerate(a, 1):
        current = [i]
        for j, right in enumerate(b, 1):
            current.append(min(current[-1] + 1, previous[j] + 1, previous[j - 1] + (left != right)))
        previous = current
    return previous[-1]


def error_rate(reference, hypothesis) -> float:
    return edit_distance(reference, hypothesis) / max(1, len(reference))
