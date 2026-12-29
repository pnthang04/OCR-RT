"""Tạo ảnh dòng chữ tiếng Việt và ghép với dòng scan thật để train bộ đọc chữ.

Nhãn ghi theo định dạng PaddleOCR có thêm bề rộng, chiều cao: <ảnh>\t<chữ>\t<w>\t<h>.
"""

import argparse
import glob
import json
import multiprocessing as mp
import os
import random
import re
import unicodedata
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
import pyarrow.parquet as pq
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
from rapidfuzz import fuzz, process
from receipt_lines import contrast, receipt_line, render_receipt

VOWELS = "aăâeêioôơuưy"
TONES = ["", "\u0300", "\u0301", "\u0303", "\u0309", "\u0323"]
VIET = {unicodedata.normalize("NFC", v + t) for v in VOWELS for t in TONES} | {"đ"}
VIET |= {c.upper() for c in VIET}
UNITS = ["đồng", "VNĐ", "triệu đồng", "tỷ đồng", "%", "kg", "m2", "người", "ngày"]
FONT_KEEP = re.compile(
    r"Liberation|DejaVu|NotoSans-|NotoSerif-|NotoSansDisplay-|NotoSerifDisplay-|Roboto|OpenSans|Tinos|Arimo"
)


def clean(text):
    text = unicodedata.normalize("NFC", text).replace("\u00d0", "Đ").replace("\u00f0", "đ")
    return " ".join(text.split())


def viet_fonts(folders, keep=FONT_KEEP):
    fonts = []
    for path in sorted(p for d in folders for p in glob.glob(f"{d}/**/*.[to]tf", recursive=True)):
        if not keep.search(os.path.basename(path)):
            continue
        try:
            cmap = TTFont(path, lazy=True).getBestCmap()
        except Exception:
            continue
        if all(ord(c) in cmap for c in VIET):
            fonts.append(path)
    return fonts


def number_line(rng):
    day, month, year = rng.randint(1, 31), rng.randint(1, 12), rng.randint(1975, 2030)
    money = f"{rng.randint(1, 999)}" + "".join(f".{rng.randint(0, 999):03d}" for _ in range(rng.randint(1, 3)))
    return rng.choice(
        [
            f"ngày {day:02d} tháng {month:02d} năm {year}",
            f"Ngày {day}/{month}/{year}",
            f"Số: {rng.randint(1, 9999)}/{rng.choice(['QĐ', 'TB', 'NQ', 'CV', 'KH'])}-{rng.choice(['UBND', 'BTC', 'SYT', 'BGDĐT'])}",
            f"{rng.choice(['Tổng cộng', 'Số tiền', 'Thành tiền', 'Đơn giá'])}: {money} {rng.choice(UNITS[:2])}",
            f"{rng.randint(0, 999)},{rng.randint(0, 99)} {rng.choice(UNITS)}",
            f"Điện thoại: 0{rng.randint(10, 99)}{rng.randint(1000000, 9999999)}",
            f"{rng.randint(1, 30)}. {money}",
            f"Mã số: {rng.randint(10**7, 10**10)}",
        ]
    )


def rare_line(rng, by_char):
    """Chọn đều theo từng chữ có dấu để chữ hiếm như Ẵ, Ỡ cũng xuất hiện đủ nhiều."""
    words = []
    for _ in range(rng.randint(1, 8)):
        char = rng.choice(sorted(by_char))
        word = rng.choice(by_char[char])
        words.append(rng.choice([word, word, word.upper(), word.capitalize()]))
    return " ".join(words)


def text_line(rng, corpus, by_char):
    kind = rng.random()
    if kind < 0.15:
        return number_line(rng)
    if kind < 0.3:
        return rare_line(rng, by_char)
    words = rng.choice(corpus).split()
    count = rng.choice([1, 2, 3, 5, 8, 12, 15, 18, 20])
    start = rng.randint(0, max(0, len(words) - count))
    text = " ".join(words[start : start + count])
    if rng.random() < 0.12:
        text = text.upper()
    if rng.random() < 0.1:
        text = f"{rng.choice(['-', '+', 'a)', 'b)', 'c)', '1.', '2.', 'Điều 3.', '•'])} {text}"
    if rng.random() < 0.25 and text[-1:].isalnum():
        text += rng.choice([".", ",", ";", ":", "./."])
    return text[:105].strip()


def degrade(img, rng, np_rng):
    """Giả lập scan hoặc ảnh chụp điện thoại; mạnh hơn bộ giả lập ở giai đoạn 1."""
    h, w = img.shape[:2]
    if rng.random() < 0.6:
        shift = h * 0.1
        src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
        dst = src + np_rng.uniform(-shift, shift, (4, 2)).astype(np.float32)
        img = cv2.warpPerspective(img, cv2.getPerspectiveTransform(src, dst), (w, h), borderMode=cv2.BORDER_REPLICATE)
    if rng.random() < 0.3:
        amp, period = rng.uniform(0.5, h * 0.05), rng.uniform(4, 14) * h
        xs, ys = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
        ys = ys + (amp * np.sin(2 * np.pi * xs / period + rng.uniform(0, 6))).astype(np.float32)
        img = cv2.remap(img, xs, ys, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if rng.random() < 0.5:
        scale = rng.uniform(16, 34) / h
        if scale < 1:
            small = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
            img = cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)
    if rng.random() < 0.4:
        img = cv2.GaussianBlur(img, (0, 0), rng.uniform(0.4, 1.6))
    elif rng.random() < 0.25:
        size = rng.choice([3, 5, 7])
        kernel = np.zeros((size, size), np.float32)
        if rng.random() < 0.5:
            kernel[size // 2] = 1 / size
        else:
            kernel[:, size // 2] = 1 / size
        img = cv2.filter2D(img, -1, kernel)
    img = img.astype(np.float32)
    shadow = rng.random() < 0.5
    if shadow:
        light = np.linspace(rng.uniform(0.4, 1.05), rng.uniform(0.4, 1.05), w)[None, :, None]
        img = img * light * np.linspace(rng.uniform(0.8, 1), rng.uniform(0.8, 1), h)[:, None, None]
    if rng.random() < 0.5:
        img += np_rng.normal(0, rng.uniform(2, 16), img.shape)
    img = np.clip(img, 0, 255).astype(np.uint8)
    if not shadow and rng.random() < 0.25:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        _, gray = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        img = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    return img


def render(text, font_path, rng, np_rng):
    size = rng.randint(28, 46)
    font = ImageFont.truetype(font_path, size)
    left, top, right, bottom = font.getbbox(text)
    pad_x, pad_top, pad_bottom = (rng.randint(1, size // 2), rng.randint(1, size // 3), rng.randint(1, size // 3))
    paper = np.array([rng.randint(200, 255)] * 3) - np_rng.integers(0, 25, 3)
    ink = np.array([rng.randint(0, 90)] * 3) + np_rng.integers(0, 30, 3)
    if rng.random() < 0.05:
        paper, ink = ink, paper
    canvas = Image.new("RGB", (right - left + 2 * pad_x, bottom - top + pad_top + pad_bottom), tuple(map(int, paper)))
    draw = ImageDraw.Draw(canvas)
    draw.text((pad_x - left, pad_top - top), text, font=font, fill=tuple(map(int, ink)))
    if rng.random() < 0.08:
        y = canvas.height - pad_bottom // 2 - 1
        draw.line((0, y, canvas.width, y), fill=tuple(map(int, ink)), width=rng.randint(1, 2))
    return degrade(np.array(canvas)[:, :, ::-1].copy(), rng, np_rng)


def init(corpus, by_char, fonts, out, seed, receipt=0.0, receipt_fonts=()):
    global CORPUS, BY_CHAR, FONTS, OUT, SEED, RECEIPT, RECEIPT_FONTS
    CORPUS, BY_CHAR, FONTS, OUT, SEED = corpus, by_char, fonts, out, seed
    RECEIPT, RECEIPT_FONTS = receipt, list(receipt_fonts)
    cv2.setNumThreads(1)


def pick_font(rng):
    """Ưu tiên Liberation Serif (cùng kiểu chữ Times) và phông có dấu chồng như Times, Arial (stacked_fonts.py)."""
    stacked = [f for f in FONTS if "-Stacked" in f]
    fonts = stacked if stacked and rng.random() < 0.6 else [f for f in FONTS if "-Stacked" not in f]
    times = [f for f in fonts if "LiberationSerif" in f]
    return rng.choice(times if times and rng.random() < 0.35 else fonts)


def make(index):
    rng, np_rng = random.Random(SEED + index), np.random.default_rng(SEED + index)
    if RECEIPT and rng.random() < RECEIPT:
        drawn, text = receipt_line(rng)
        font = rng.choice(RECEIPT_FONTS) if RECEIPT_FONTS and rng.random() < 0.65 else pick_font(rng)
        for _ in range(6):  # vẽ lại nếu chữ chìm hẳn vào nền
            img = degrade(render_receipt(drawn, font, rng, np_rng, receipt_line(rng)[0]), rng, np_rng)
            if contrast(img) > 15:
                break
        else:
            return None
        folder = "receipt"
    else:
        text = text_line(rng, CORPUS, BY_CHAR)
        if not text:
            return None
        img = render(text, pick_font(rng), rng, np_rng)
        folder = "syn"
    name = f"{folder}/{index // 5000:03d}/{index:07d}.jpg"
    cv2.imwrite(f"{OUT}/{name}", img, [cv2.IMWRITE_JPEG_QUALITY, rng.randint(30, 95)])
    return f"{name}\t{text}\t{img.shape[1]}\t{img.shape[0]}\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--wiki", required=True)
    parser.add_argument("--scan", required=True)
    parser.add_argument("--test", required=True, help="Tập test, chỉ dùng để loại dòng trùng.")
    parser.add_argument("--dict", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--count", type=int, default=100000)
    parser.add_argument("--seed", type=int, default=0, help="Đổi để tạo loạt ảnh khác.")
    parser.add_argument("--fonts", nargs="*", default=[], help="Thư mục phông bổ sung.")
    parser.add_argument("--receipt", type=float, default=0.0, help="Tỉ lệ dòng kiểu hoá đơn trong dữ liệu tạo.")
    parser.add_argument("--receipt_fonts", nargs="*", default=[], help="Thư mục phông kiểu máy tính tiền.")
    parser.add_argument("--real_repeat", type=int, default=3)
    args = parser.parse_args()
    out = Path(args.out)
    allowed = set(Path(args.dict).read_text(encoding="utf-8").split("\n")) | {" "}
    test_texts = [clean(t) for t in pq.read_table(args.test, columns=["text"])["text"].to_pylist()]
    test_set = set(test_texts)

    lines, heads = [], Counter()
    for text in pq.read_table(args.wiki, columns=["text"])["text"].to_pylist():
        for line in text.split("\n"):
            line = clean(line)
            if len(line) < 40 or "là một loài" in line or not set(line) <= allowed or line in test_set:
                continue
            head = " ".join(line.split()[:3])
            heads[head] += 1
            if heads[head] <= 3 and sum(c in VIET for c in line.lower()) > 5:
                lines.append(line)
    random.Random(2).shuffle(lines)
    corpus = [line[:600] for line in lines[:200000]]
    counts = Counter(w for line in corpus for w in re.findall(r"[^\W\d_]+", line.lower()))
    by_char = {}
    for word, count in counts.items():
        if count >= 5 and len(word) <= 7:
            for char in set(word) & VIET:
                by_char.setdefault(char, []).append(word)

    (out / "scan").mkdir(parents=True, exist_ok=True)
    rows, dropped = [], {"trùng test": 0, "ký tự lạ": 0}
    table = pq.read_table(args.scan).to_pylist()
    texts = [clean(r["text"]) for r in table]
    near = process.cdist(texts, test_texts, scorer=fuzz.ratio, score_cutoff=90, workers=-1, dtype=np.uint8).max(axis=1)
    for i, (row, text) in enumerate(zip(table, texts)):
        if near[i]:
            dropped["trùng test"] += 1
            continue
        if not text or not set(text) <= allowed:
            dropped["ký tự lạ"] += 1
            continue
        img = cv2.imdecode(np.frombuffer(row["image"]["bytes"], np.uint8), cv2.IMREAD_COLOR)
        cv2.imwrite(f"{out}/scan/{i:05d}.jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 92])
        rows.append((i, text, img))
    random.Random(0).shuffle(rows)
    val_rows, train_rows = rows[:600], rows[600:]
    train = [f"scan/{i:05d}.jpg\t{t}\t{m.shape[1]}\t{m.shape[0]}\n" for i, t, m in train_rows] * args.real_repeat
    val = [f"scan/{i:05d}.jpg\t{t}\n" for i, t, _ in val_rows]
    (out / "scan_photo").mkdir(exist_ok=True)
    for i, text, img in train_rows:
        for k in range(args.real_repeat):  # mỗi lần lặp là một kiểu làm xấu khác nhau
            seed = args.seed + 100000 * k + i
            rng, np_rng = random.Random(seed), np.random.default_rng(seed)
            worse = degrade(img, rng, np_rng)
            name = f"scan_photo/{i:05d}_{k}.jpg"
            cv2.imwrite(f"{out}/{name}", worse, [cv2.IMWRITE_JPEG_QUALITY, rng.randint(30, 95)])
            train.append(f"{name}\t{text}\t{worse.shape[1]}\t{worse.shape[0]}\n")

    fonts = viet_fonts(["/usr/share/fonts", *args.fonts])
    for part in range((args.count + 600) // 5000 + 1):
        for folder in ("syn", "receipt"):
            (out / f"{folder}/{part:03d}").mkdir(parents=True, exist_ok=True)
    receipt_fonts = viet_fonts(args.receipt_fonts, re.compile(""))
    setup = (corpus, by_char, fonts, str(out), args.seed, args.receipt, receipt_fonts)
    with mp.get_context("spawn").Pool(initializer=init, initargs=setup) as pool:
        made = [r for r in pool.imap(make, range(args.count + 600), chunksize=200) if r]
    val += ["\t".join(r.split("\t")[:2]) + "\n" for r in made[:600]]
    train += made[600:]
    random.Random(1).shuffle(train)
    (out / "train.txt").write_text("".join(train), encoding="utf-8")
    (out / "val.txt").write_text("".join(val), encoding="utf-8")
    counts = {c: 0 for c in VIET}
    for line in train:
        for c in line.split("\t")[1]:
            if c in counts:
                counts[c] += 1
    print(
        json.dumps(
            {
                "font": len(fonts),
                "font hoá đơn": len(receipt_fonts),
                "dòng hoá đơn": sum(r.startswith("receipt/") for r in made),
                "câu nguồn": len(corpus),
                "chữ có từ mẫu": len(by_char),
                "scan train": len(train_rows),
                "bỏ": dropped,
                "tạo": len(made),
                "train": len(train),
                "val": len(val),
                "chữ hiếm nhất": sorted(counts.items(), key=lambda x: x[1])[:12],
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
