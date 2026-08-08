from __future__ import annotations

import json
import importlib.util
import math
import os
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import torch
import torchvision.transforms as T
import yaml
from PIL import Image
from torch.nn.utils.rnn import pad_sequence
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


def load_model_and_tokenizer(
    model_name: str,
    dtype: torch.dtype,
    use_flash_attention: bool = True,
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


def _chat_batches(question: str, answer: str, system_prompt: str | None) -> tuple[list[str], list[str]]:
    texts, roles = [], []
    if system_prompt:
        texts.append(f"<|im_start|>system\n{system_prompt}<|im_end|>\n")
        roles.append("system")
    texts.extend([
        f"<|im_start|>user\n{question}<|im_end|>\n",
        f"<|im_start|>assistant\n{answer}<|im_end|>\n",
    ])
    roles.extend(["user", "assistant"])
    return texts, roles


def encode_sample(tokenizer, model, text: str, patch_count: int, max_length: int):
    image_tokens = "<img>" + "<IMG_CONTEXT>" * (model.num_image_token * patch_count) + "</img>"
    question = image_tokens + "\n" + PROMPT
    batches, roles = _chat_batches(question, text, getattr(model, "system_message", None))
    encoded, labels = [], []
    assistant_prefix_len = len(tokenizer("<|im_start|>assistant\n", add_special_tokens=False).input_ids)
    for batch, role in zip(batches, roles):
        ids = tokenizer(batch, add_special_tokens=False).input_ids
        target = ids.copy()
        if role != "assistant":
            target = [IGNORE_INDEX] * len(ids)
        else:
            target[:assistant_prefix_len] = [IGNORE_INDEX] * assistant_prefix_len
            target[-1:] = [IGNORE_INDEX]
        encoded.extend(ids)
        labels.extend(target)
    return (
        torch.tensor(encoded[:max_length], dtype=torch.long),
        torch.tensor(labels[:max_length], dtype=torch.long),
    )


class OCRDataset(torch.utils.data.Dataset):
    def __init__(self, file: str | Path, tokenizer, model, max_length=4096, image_size=448, max_patches=4):
        self.base = Path(file).resolve().parent
        with open(file, encoding="utf-8") as handle:
            self.rows = [json.loads(line) for line in handle if line.strip()]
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
            "attention_mask": input_ids.ne(self.pad_token_id),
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
