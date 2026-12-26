#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from multiprocessing import Pool
from pathlib import Path

import torch

from src.vintern_ocr import (OCRDataset, edit_distance, generate_batch, load_model_and_tokenizer,
                             nfc, read_config, resolve_dtype)


def score(pair: tuple[str, str]) -> tuple[int, int, int, int]:
    reference, prediction = pair
    ref_words, pred_words = reference.split(), prediction.split()
    return (
        edit_distance(reference, prediction), len(reference),
        edit_distance(ref_words, pred_words), len(ref_words),
    )


def summarize(pairs: list[tuple[str, str]], scores: list[tuple[int, int, int, int]]) -> dict[str, float]:
    char_errors, char_total, word_errors, word_total = map(sum, zip(*scores))
    page_cer = sorted(errors / max(1, total) for errors, total, _, _ in scores)
    return {
        "samples": len(pairs),
        "cer": char_errors / max(1, char_total),
        "wer": word_errors / max(1, word_total),
        "median_page_cer": page_cer[len(page_cer) // 2],
        "exact_match": sum(ref == pred for ref, pred in pairs) / len(pairs),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--config", default="configs/vintern_ocr.yaml")
    parser.add_argument("--max_samples", type=int)
    parser.add_argument("--max_new_tokens", type=int, default=2048)
    parser.add_argument("--batch_size", type=int, default=1)
    parser.add_argument("--num_workers", type=int, default=2)
    parser.add_argument("--output", type=Path, default=Path("outputs/eval_results.json"))
    args = parser.parse_args()
    config = read_config(args.config)
    train_cfg, model_cfg, data_cfg = config["training"], config["model"], config["data"]
    dtype = resolve_dtype(train_cfg["bf16"], train_cfg["fp16"])
    checkpoint = Path(args.checkpoint)
    if (checkpoint / "adapter_config.json").exists():
        raise ValueError("Checkpoint LoRA không còn được hỗ trợ; hãy dùng checkpoint full fine-tune.")
    model, tokenizer, _ = load_model_and_tokenizer(
        args.checkpoint, dtype, model_cfg.get("use_flash_attention", True),
        model_cfg.get("attn_implementation"),
    )
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device).eval()
    dataset = OCRDataset(
        data_cfg.get("test_file", data_cfg["val_file"]), tokenizer, model,
        data_cfg["max_length"], model_cfg["image_size"], model_cfg["max_dynamic_patches"]
    )
    if args.max_samples:
        dataset.rows = dataset.rows[:args.max_samples]
        dataset.shifted = dataset.shifted[:args.max_samples]
    # Gom trang dài gần nhau để một batch không phải chờ trang dài nhất của cả tập.
    order = sorted(range(len(dataset)), key=lambda i: len(dataset.rows[i]["text"]), reverse=True)
    loader = torch.utils.data.DataLoader(
        torch.utils.data.Subset(dataset, order), batch_size=args.batch_size,
        num_workers=args.num_workers, collate_fn=list,
    )
    pairs: list[tuple[str, str]] = [("", "")] * len(dataset)
    done = 0
    for batch in loader:
        predictions = generate_batch(
            model, tokenizer, [item["pixel_values"] for item in batch], args.max_new_tokens
        )
        for item, prediction in zip(batch, predictions):
            pairs[order[done]] = (nfc(item["row"]["text"]), nfc(prediction))
            done += 1
        print(f"Đã sinh {done}/{len(dataset)} trang", flush=True)
    with Pool(max(1, args.num_workers)) as pool:
        scores = pool.map(score, pairs, chunksize=4)
    aligned = [i for i in range(len(pairs)) if not dataset.shifted[i]]
    results = {
        "checkpoint": args.checkpoint,
        "max_new_tokens": args.max_new_tokens,
        **summarize(pairs, scores),
        # Trang có nhãn trượt trang (xem shifted_label_flags) làm CER cao dù model đọc đúng.
        "aligned_labels_only": summarize([pairs[i] for i in aligned], [scores[i] for i in aligned])
        if aligned else None,
        "examples": [
            {"gt": ref, "pred": pred, "cer": row[0] / max(1, row[1])}
            for (ref, pred), row in zip(pairs[:5], scores)
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    with open(args.output.with_suffix(".predictions.jsonl"), "w", encoding="utf-8") as handle:
        for row, (_, prediction), values, shifted in zip(dataset.rows, pairs, scores, dataset.shifted):
            handle.write(json.dumps({
                "image_path": row["image_path"], "gt": row["text"], "pred": prediction,
                "label_shifted": shifted, "cer": values[0] / max(1, values[1]),
            }, ensure_ascii=False) + "\n")
    print(json.dumps({key: value for key, value in results.items() if key != "examples"}, indent=2))


if __name__ == "__main__":
    main()
