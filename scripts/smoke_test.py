#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.vintern_ocr import (  # noqa: E402
    OCRCollator,
    OCRDataset,
    PROMPT,
    load_model_and_tokenizer,
    read_config,
    resolve_dtype,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default=str(ROOT / "configs/vintern_ocr.yaml"))
    parser.add_argument("--max_samples", type=int, default=2)
    args = parser.parse_args()
    if args.max_samples < 1 or args.max_samples > 16:
        parser.error("--max_samples phải từ 1 đến 16")
    config = read_config(args.config)
    train_cfg, model_cfg, data_cfg = config["training"], config["model"], config["data"]
    dtype = resolve_dtype(train_cfg["bf16"], train_cfg["fp16"])
    model, tokenizer, attention = load_model_and_tokenizer(
        model_cfg["name"], dtype, model_cfg.get("use_flash_attention", True)
    )
    model.img_context_token_id = tokenizer.convert_tokens_to_ids("<IMG_CONTEXT>")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device).eval()
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats(device)
    dataset = OCRDataset(
        data_cfg["train_file"], tokenizer, model, data_cfg["max_length"],
        model_cfg["image_size"], model_cfg["max_dynamic_patches"]
    )
    count = min(args.max_samples, len(dataset))
    for index in range(count):
        item = dataset[index]
        batch = OCRCollator(tokenizer.pad_token_id)([item])
        batch = {
            key: value.to(device=device, dtype=dtype if key == "pixel_values" else None)
            for key, value in batch.items()
        }
        with torch.inference_mode():
            loss = model(**batch).loss
        if not torch.isfinite(loss):
            raise RuntimeError(f"Loss không finite ở sample {index}: {loss.item()}")
        with torch.inference_mode():
            prediction = model.chat(
                tokenizer, batch["pixel_values"], PROMPT,
                {"max_new_tokens": 32, "do_sample": False},
                num_patches_list=[len(batch["pixel_values"])],
            )
        print(f"sample={index} patches={len(batch['pixel_values'])} loss={loss.item():.4f} pred={prediction[:100]!r}")
    memory = ""
    if device.type == "cuda":
        allocated = torch.cuda.memory_allocated(device) / 1024**3
        peak = torch.cuda.max_memory_allocated(device) / 1024**3
        memory = f", allocated={allocated:.2f} GiB, peak={peak:.2f} GiB"
    print(f"Smoke test thành công: {count} sample, {device}, {dtype}, attention={attention}{memory}")


if __name__ == "__main__":
    main()
