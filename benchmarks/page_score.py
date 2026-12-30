"""Chấm cả hai bước, tìm dòng rồi đọc chữ, trên ảnh nguyên tấm có nhãn ở một số dòng.

Cách dùng: python page_score.py <kết quả của page_read.mjs ...>
Chỉ chấm những dòng có nhãn. Với mỗi dòng, ghép chữ của các khung máy tìm được nằm chồng lên dòng đó.
Khung máy tìm có thể dài hơn vùng được khoanh, nên nhãn được so với đoạn khớp nhất trong chữ ghép ("CER"),
và không phạt phần chữ thừa ở hai đầu. "CER_chat" phạt cả phần thừa.
"Chuẩn" là cách chấm quen dùng: ghép một khung với một dòng khi IoU từ 0,5, dòng không ghép được tính là sai hết.
"""

import json
import sys

import cv2
import numpy as np
from common import nfc
from metrics import digits, norm
from rapidfuzz.distance import Levenshtein


def inside(label, text):
    """Số lỗi ít nhất khi so nhãn với một đoạn bất kỳ của `text`."""
    row = [0] * (len(text) + 1)
    for i, a in enumerate(label, 1):
        previous, row[0] = row[0], i
        for j, b in enumerate(text, 1):
            previous, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, previous + (a != b))
    return min(row)


def corners(box):
    cos, sin = np.cos(box["angle"]), np.sin(box["angle"])
    u, v = np.array([-1, 1, 1, -1]) * box["w"] / 2, np.array([-1, -1, 1, 1]) * box["h"] / 2
    return np.stack([box["cx"] + u * cos - v * sin, box["cy"] + u * sin + v * cos], axis=1)


def match(points, boxes):
    """Trả về phần diện tích dòng được khung máy phủ lên, và các khung thuộc về dòng đó."""
    points = cv2.convexHull(np.float32(points))
    area = max(1.0, cv2.contourArea(points))
    low, high = points.min(axis=(0, 1)), points.max(axis=(0, 1))
    scale = min(1.0, 400 / max(high - low))
    size = tuple(int(v) + 3 for v in (high - low) * scale)

    def mask(shape):
        canvas = np.zeros(size[::-1], np.uint8)
        return cv2.fillPoly(canvas, [np.int32(np.round((shape.reshape(-1, 2) - low) * scale + 1))], 1)

    target, union, mine = mask(points), np.zeros(size[::-1], np.uint8), []
    for box in boxes:
        shape = cv2.convexHull(np.float32(corners(box)))
        common = cv2.intersectConvexConvex(points, shape)[0]
        if common > 0:
            union |= mask(shape)
        if common > 0.5 * min(area, box["w"] * box["h"]):
            mine.append(box)
    return float((target & union).sum() / max(1, target.sum())), mine


def overlap(points, box):
    a, b = cv2.convexHull(np.float32(points)), cv2.convexHull(np.float32(corners(box)))
    common = cv2.intersectConvexConvex(a, b)[0]
    return common / max(1e-9, cv2.contourArea(a) + cv2.contourArea(b) - common)


def pair(lines, boxes):
    """Ghép một dòng với một khung, IoU lớn ghép trước, bỏ cặp dưới 0,5."""
    found, used = {}, set()
    pairs = [(overlap(line["points"], box), i, j) for i, line in enumerate(lines) for j, box in enumerate(boxes)]
    for value, i, j in sorted(pairs, reverse=True):
        if value >= 0.5 and i not in found and j not in used:
            found[i] = boxes[j]
            used.add(j)
    return found


def standard(rows):
    """`rows`: (nhãn, chữ của khung ghép được hoặc None)."""
    size = sum(len(label) for label, _ in rows)
    words = sum(len(label.split()) for label, _ in rows)
    return {
        "recall_IoU_0.5": round(100 * float(np.mean([text is not None for _, text in rows])), 1),
        "tim_va_doc_dung_ca_dong": round(100 * float(np.mean([label == text for label, text in rows])), 1),
        "CER": round(100 * sum(Levenshtein.distance(label, text or "") for label, text in rows) / size, 2),
        "WER": round(
            100 * sum(Levenshtein.distance(label.split(), (text or "").split()) for label, text in rows) / words, 1
        ),
    }


def summary(rows, groups):
    """`rows`: (nhãn, chữ đọc được, tìm thấy dòng). Khoảng 95% lấy mẫu lại theo tấm ảnh."""
    errors = np.array([inside(label, text) for label, text, _ in rows], float)
    strict = np.array([Levenshtein.distance(label, text) for label, text, _ in rows], float)
    size = np.array([len(label) for label, _, _ in rows], float)
    pages = [np.flatnonzero(groups == g) for g in np.unique(groups)]
    rng = np.random.default_rng(0)
    totals = np.array([[errors[p].sum(), size[p].sum()] for p in pages])
    draws = totals[rng.integers(0, len(pages), (1000, len(pages)))].sum(axis=1)
    low, high = np.percentile(100 * draws[:, 0] / draws[:, 1], [2.5, 97.5])
    numeric = ["".join(digits(label)) not in "".join(digits(text)) for label, text, _ in rows if digits(label)]
    return {
        "CER": round(100 * errors.sum() / size.sum(), 2),
        "khoang_95": [round(float(low), 2), round(float(high), 2)],
        "CER_chat": round(100 * strict.sum() / size.sum(), 2),
        "dong_dung_het": round(100 * float((errors == 0).mean()), 1),
        "dong_co_so_bi_sai_so": round(100 * float(np.mean(numeric)), 1),
        "tim_thay_dong": round(100 * float(np.mean([seen for _, _, seen in rows])), 1),
    }


def main():
    pages = [page for path in sys.argv[1:] for page in json.load(open(path, encoding="utf-8"))]
    turned = [page for page in pages if sideways(page)]
    report("TẤT CẢ", pages)
    if turned:
        report("ảnh có chữ nằm ngang", [page for page in pages if not sideways(page)])
        report("ảnh có chữ nằm dọc", turned)


def sideways(page):
    """Phần lớn dòng có nhãn cao hơn rộng: ảnh bị xoay 90 độ."""
    size = [np.ptp(np.array(line["points"]), axis=0) for line in page["lines"]]
    return sum(h > w for w, h in size) > len(size) / 2


def report(title, pages):
    lines = [(i, line) for i, page in enumerate(pages) for line in page["lines"]]
    groups = np.array([i for i, _ in lines])
    labels = [norm(nfc(line["text"])) for _, line in lines]
    print(f"\n{title}: {len(pages)} ảnh, {len(lines)} dòng có nhãn, {sum(map(len, labels))} ký tự")
    out = {}
    for reader in lines[0][1]["texts"]:
        rows = [(label, norm(nfc(line["texts"][reader])), True) for label, (_, line) in zip(labels, lines)]
        out[f"khung người khoanh + {reader}"] = summary(rows, groups)
    for finder in pages[0]["found"]:
        matched = [match(line["points"], pages[i]["found"][finder]["boxes"]) for i, line in lines]
        for reader in lines[0][1]["texts"]:
            rows = [
                (label, norm(nfc(" ".join(box["texts"][reader] for box in mine))), cover >= 0.5)
                for label, (cover, mine) in zip(labels, matched)
            ]
            out[f"tìm dòng {finder} + {reader}"] = summary(rows, groups)
        paired = [pair(page["lines"], page["found"][finder]["boxes"]) for page in pages]
        for reader in lines[0][1]["texts"]:
            rows = [
                (norm(nfc(line["text"])), norm(nfc(found[i]["texts"][reader])) if i in found else None)
                for page, found in zip(pages, paired)
                for i, line in enumerate(page["lines"])
            ]
            out[f"chuẩn, {finder} + {reader}"] = standard(rows)
        times = [page["found"][finder]["ms"] for page in pages]
        print(
            finder,
            "ms mỗi ảnh:",
            round(float(np.median(times))),
            "| khung mỗi ảnh:",
            np.median([len(p["found"][finder]["boxes"]) for p in pages]),
        )
    for name, scores in out.items():
        print(name, json.dumps(scores, ensure_ascii=False))


if __name__ == "__main__":
    main()
