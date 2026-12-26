import re
import unicodedata
from types import SimpleNamespace

import torch

from src.vintern_ocr import (
    IGNORE_INDEX,
    OCRCollator,
    answer_token_loss,
    build_prompt,
    edit_distance,
    encode_sample,
    error_rate,
    nfc,
    shifted_label_flags,
)


def test_metrics_preserve_vietnamese_and_newlines():
    decomposed = "a\u0301\nB"
    assert nfc(decomposed) == unicodedata.normalize("NFC", decomposed)
    assert edit_distance("abc", "adc") == 1
    assert error_rate("abc", "adc") == 1 / 3


class FakeTokenizer:
    """Mỗi token đặc biệt là một id; mọi ký tự khác là một id riêng."""

    pad_token_id = 0
    special = ["<|im_start|>", "<|im_end|>", "<IMG_CONTEXT>", "<img>", "</img>"]

    def __call__(self, text, add_special_tokens=False):
        parts = re.split("(" + "|".join(map(re.escape, self.special)) + ")", text)
        ids = []
        for part in parts:
            ids.extend([1 + self.special.index(part)] if part in self.special else [10 + ord(c) for c in part])
        return SimpleNamespace(input_ids=ids)


FAKE_MODEL = SimpleNamespace(num_image_token=3, system_message="Hệ thống")


def test_prompt_matches_hermes2_chat_template():
    prompt = build_prompt(FAKE_MODEL, 2)
    assert "<|im_end|>\n" not in prompt
    assert prompt.count("<IMG_CONTEXT>") == 6
    assert prompt.startswith("<|im_start|>system\nHệ thống<|im_end|><|im_start|>user\n<img>")
    assert prompt.endswith("<|im_end|><|im_start|>assistant\n")


def test_loss_covers_only_answer_and_end_token():
    tokenizer = FakeTokenizer()
    input_ids, labels = encode_sample(tokenizer, FAKE_MODEL, "Áb\n", 1, 4096)
    kept = labels[labels != IGNORE_INDEX].tolist()
    assert kept == tokenizer("Áb\n<|im_end|>").input_ids
    assert input_ids[-len(kept):].tolist() == kept
    assert len(encode_sample(tokenizer, FAKE_MODEL, "x" * 50, 1, 40)[0]) == 40


def test_collator_masks_padding_by_length_not_by_pad_id():
    def item(ids):
        tensor = torch.tensor(ids)
        return {"input_ids": tensor, "labels": tensor, "pixel_values": torch.zeros(1, 3, 2, 2)}

    batch = OCRCollator(pad_token_id=0)([item([5, 0, 6]), item([7])])
    assert batch["attention_mask"].tolist() == [[True, True, True], [True, False, False]]
    assert batch["labels"][1].tolist() == [7, IGNORE_INDEX, IGNORE_INDEX]


def test_answer_token_loss_matches_full_cross_entropy():
    torch.manual_seed(0)
    head = torch.nn.Linear(8, 20)
    hidden = torch.randn(2, 30, 8, requires_grad=True)
    labels = torch.randint(0, 20, (2, 30))
    labels[:, :12] = IGNORE_INDEX
    loss = answer_token_loss(head, hidden, labels, chunk_size=7)
    expected = torch.nn.functional.cross_entropy(
        head(hidden)[:, :-1].reshape(-1, 20), labels[:, 1:].reshape(-1), ignore_index=IGNORE_INDEX
    )
    assert torch.allclose(loss, expected)
    grads = [torch.autograd.grad(value, hidden, retain_graph=True)[0] for value in (loss, expected)]
    assert torch.allclose(*grads, atol=1e-7)


def test_shifted_labels_start_at_first_redacted_email_of_each_document():
    rows = [
        {"doc_id": "a", "page_number": 2, "text": "trang ba"},
        {"doc_id": "a", "page_number": 0, "text": "trang một"},
        {"doc_id": "a", "page_number": 1, "text": "liên hệ email@example.com"},
        {"doc_id": "b", "page_number": 3, "text": "tài liệu khác"},
    ]
    assert shifted_label_flags(rows) == [True, False, True, False]
