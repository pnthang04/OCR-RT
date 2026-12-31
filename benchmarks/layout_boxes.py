"""Điểm khớp khung hình và khung bảng của bước chia vùng: python layout_boxes.py <trang.json> <chi_tiet/tên.json> ...

trang.json cần thêm "wh" (cỡ trang) và "hinh", "bang" (danh sách đa giác 8 số). Khung đoán nằm trên ảnh đã làm phẳng nên được
co về cỡ trang gốc; trang bị cong nhiều sẽ lệch, vì vậy chỉ dùng cho bộ ảnh phẳng như SEA-Vision. Khớp khi IoU từ 0,5.
"""

import json
import sys

KINDS = {"hinh": {"image", "chart", "figure", "header_image", "footer_image", "seal"}, "bang": {"table"}}


def iou(a, b):
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    both = max(0, w) * max(0, h)
    return both / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - both + 1e-9)


def matched(found, truth, least=0.5):
    """Số khung khớp. found: [(điểm, khung)], khung chắc chắn hơn được chọn trước; mỗi khung đáp án dùng một lần."""
    left = list(truth)
    for _, box in sorted(found, key=lambda x: -x[0]):
        best = max(left, key=lambda t: iou(box, t), default=None)
        if best is not None and iou(box, best) >= least:
            left.remove(best)
    return len(truth) - len(left)


def main(meta, *files):
    pages = json.load(open(meta, encoding="utf-8"))
    for path in files:
        details = json.load(open(path, encoding="utf-8"))
        for kind, labels in KINDS.items():
            hit = guessed = real = 0
            for name, page in pages.items():
                d = details.get(name) or {}
                w, h = page["wh"]
                H, W = d.get("co") or (h, w)
                scale = w / W, h / H, w / W, h / H
                boxes = [b for b in d.get("bo_cuc", []) if b[0] in labels]
                found = [(s, [z * k for z, k in zip(box, scale, strict=True)]) for _, s, box in boxes]
                truth = [[min(p[::2]), min(p[1::2]), max(p[::2]), max(p[1::2])] for p in page[kind]]
                hit, guessed, real = hit + matched(found, truth), guessed + len(found), real + len(truth)
            f1 = 200 * hit / max(1, guessed + real)
            print(path, kind, f"F1 {f1:.1f} đúng {100 * hit / max(1, guessed):.1f} đủ {100 * hit / max(1, real):.1f}")


if __name__ == "__main__":
    main(*sys.argv[1:])
