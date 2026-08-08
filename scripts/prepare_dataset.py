#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import random
import shutil
import sys
import unicodedata
import zipfile
from pathlib import Path

from huggingface_hub import hf_hub_download
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DATASET_ID = "Leo1903/meddiesOCR"


def valid_image(path: Path) -> bool:
    try:
        with Image.open(path) as image:
            image.verify()
        return True
    except (OSError, ValueError):
        return False


def resolve_image(images_dir: Path, value: str) -> Path:
    candidate = Path(value)
    possibilities = [images_dir / candidate, images_dir / candidate.name]
    if candidate.parts and candidate.parts[0].lower() == "images":
        possibilities.insert(0, images_dir / Path(*candidate.parts[1:]))
    return next((path for path in possibilities if path.is_file()), possibilities[0])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_dir", type=Path, default=ROOT / "data" / "meddiesOCR")
    parser.add_argument("--output_dir", type=Path, default=ROOT / "data" / "processed")
    parser.add_argument("--val_ratio", type=float, default=0.05)
    parser.add_argument("--test_ratio", type=float, default=0.05)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if not 0 < args.val_ratio < 1 or not 0 < args.test_ratio < 1:
        parser.error("--val_ratio và --test_ratio phải nằm trong (0, 1)")
    if args.val_ratio + args.test_ratio >= 1:
        parser.error("Tổng --val_ratio và --test_ratio phải nhỏ hơn 1")

    args.data_dir.mkdir(parents=True, exist_ok=True)
    token = __import__("os").getenv("HF_TOKEN") or None
    for filename in ("annotations.jsonl", "images.zip"):
        target = args.data_dir / filename
        if not target.exists():
            hf_hub_download(
                DATASET_ID, filename, repo_type="dataset", token=token, local_dir=args.data_dir
            )

    images_dir = args.data_dir / "images"
    marker = images_dir / ".extracted"
    if not marker.exists():
        images_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(args.data_dir / "images.zip") as archive:
            for member in archive.infolist():
                parts = Path(member.filename).parts
                if parts and parts[0].lower() == "images":
                    parts = parts[1:]
                if not parts or member.is_dir():
                    continue
                destination = (images_dir / Path(*parts)).resolve()
                if images_dir.resolve() not in destination.parents:
                    raise ValueError(f"Đường dẫn không an toàn trong zip: {member.filename}")
                destination.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(member) as source, open(destination, "wb") as output:
                    shutil.copyfileobj(source, output)
        marker.touch()

    rows, rejected = [], 0
    with open(args.data_dir / "annotations.jsonl", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            try:
                row = json.loads(line)
                text = unicodedata.normalize("NFC", row.get("text", ""))
                image = resolve_image(images_dir, row["image_path"])
                if not text.strip() or not image.is_file() or not valid_image(image):
                    rejected += 1
                    continue
                row["text"] = text
                row["image_path"] = Path("..", "meddiesOCR", "images", image.relative_to(images_dir)).as_posix()
                rows.append(row)
            except (json.JSONDecodeError, KeyError, OSError) as exc:
                print(f"Bỏ dòng {line_no}: {exc}", file=sys.stderr)
                rejected += 1

    doc_ids = sorted({str(row.get("doc_id") or row["image_path"]) for row in rows})
    random.Random(args.seed).shuffle(doc_ids)
    val_count = max(1, round(len(doc_ids) * args.val_ratio)) if doc_ids else 0
    test_count = max(1, round(len(doc_ids) * args.test_ratio)) if doc_ids else 0
    val_ids = set(doc_ids[:val_count])
    test_ids = set(doc_ids[val_count:val_count + test_count])
    train = [
        row for row in rows
        if str(row.get("doc_id") or row["image_path"]) not in val_ids | test_ids
    ]
    val = [row for row in rows if str(row.get("doc_id") or row["image_path"]) in val_ids]
    test = [row for row in rows if str(row.get("doc_id") or row["image_path"]) in test_ids]
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, split in (("train", train), ("val", val), ("test", test)):
        destination = args.output_dir / f"{name}.jsonl"
        with open(destination, "w", encoding="utf-8", newline="\n") as handle:
            for row in split:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(
        f"Hợp lệ: {len(rows)} | train: {len(train)} | val: {len(val)} "
        f"| test: {len(test)} | loại: {rejected}"
    )


if __name__ == "__main__":
    main()
