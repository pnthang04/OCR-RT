#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch

from src.vintern_ocr import (OCRDataset, PROMPT, edit_distance, load_model_and_tokenizer,
                             nfc, read_config, resolve_dtype)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--config", default="configs/vintern_ocr.yaml")
    parser.add_argument("--max_samples", type=int)
    parser.add_argument("--max_new_tokens", type=int, default=2048)
    args = parser.parse_args()
    config = read_config(args.config)
    train_cfg, model_cfg, data_cfg = config["training"], config["model"], config["data"]
    dtype = resolve_dtype(train_cfg["bf16"], train_cfg["fp16"])
    checkpoint = Path(args.checkpoint)
    if (checkpoint / "adapter_config.json").exists():
        raise ValueError("Checkpoint LoRA không còn được hỗ trợ; hãy dùng checkpoint full fine-tune.")
    model, tokenizer, _ = load_model_and_tokenizer(
        str(checkpoint), dtype, model_cfg.get("use_flash_attention", True)
    )
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device).eval()
    dataset = OCRDataset(
        data_cfg.get("test_file", data_cfg["val_file"]), tokenizer, model,
        data_cfg["max_length"], model_cfg["image_size"], model_cfg["max_dynamic_patches"]
    )
    limit = min(len(dataset), args.max_samples or len(dataset))
    char_errors = char_total = word_errors = word_total = exact = 0
    samples = []
    for index in range(limit):
        item = dataset[index]
        pixels = item["pixel_values"].to(device=device, dtype=dtype)
        with torch.inference_mode():
            prediction = model.chat(
                tokenizer, pixels, PROMPT,
                {"max_new_tokens": args.max_new_tokens, "do_sample": False},
                num_patches_list=[len(pixels)],
            )
        reference, prediction = nfc(item["row"]["text"]), nfc(prediction)
        ce = edit_distance(reference, prediction)
        ref_words, pred_words = reference.split(), prediction.split()
        char_errors += ce
        char_total += len(reference)
        word_errors += edit_distance(ref_words, pred_words)
        word_total += len(ref_words)
        exact += reference == prediction
        if len(samples) < 5:
            sample = {"gt": reference, "pred": prediction, "cer": ce / max(1, len(reference))}
            samples.append(sample)
            print(f"\nGT:\n{reference}\nPRED:\n{prediction}\nCER: {sample['cer']:.6f}")
    results = {
        "samples": limit,
        "cer": char_errors / max(1, char_total),
        "wer": word_errors / max(1, word_total),
        "exact_match": exact / max(1, limit),
        "examples": samples,
    }
    output = Path("outputs/eval_results.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({key: value for key, value in results.items() if key != "examples"}, indent=2))


if __name__ == "__main__":
    main()
