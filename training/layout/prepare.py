"""Gộp trang tự tạo thành bộ COCO và viết cấu hình train PP-DocLayout-S/M cho PaddleDetection.

python prepare.py <thư mục có anh_*.tar, nhan_*.json> <thư mục làm việc> <hạt giống của tập theo dõi, ví dụ 9>

Trước đó tải vào <thư mục làm việc>: S.pdparams, M.pdparams (PP-DocLayout-{S,M}_pretrained) và cfg_S.yaml, cfg_M.yaml
(PP-DocLayout-{S,M}.yaml trong PaddleX v3.8.0, paddlex/repo_apis/PaddleDetection_api/configs). Sau đó, trong PaddleDetection:

    python tools/train.py -c <làm việc>/train_S.yaml --eval
    python tools/export_model.py -c <làm việc>/train_S.yaml -o weights=<best_model.pdparams> export_with_pir=True

Phải có export_with_pir=True, nếu không Paddle 3.3 báo lỗi khi xuất. T4 16 GB: quá 24 ảnh mỗi lượt cho bản S hoặc quá 10 cho
bản M thì dễ hết bộ nhớ, vì trang nhiều vùng tốn bộ nhớ hơn hẳn trang ít vùng.
"""

import glob
import json
import os
import random
import re
import sys
import tarfile
from multiprocessing import Pool

import cv2
from pages import CLASSES

# số ảnh mỗi lượt, tốc độ học, số vòng, số vòng giữa hai lần lưu, số tiến trình đọc ảnh
PLAN = {"S": (24, 0.01, 12, 2, 3), "M": (10, 0.005, 5, 1, 2)}
SIDE = 800  # đầu vào model lớn nhất 704, thu ảnh trước cho nhanh


def coco(pages):
    images, boxes = [], []
    for p in pages:
        images.append({"id": len(images) + 1, "file_name": p["f"], "width": p["w"], "height": p["h"]})
        for name, (x0, y0, x1, y1) in p["k"]:
            w, h = x1 - x0, y1 - y0
            box = {"id": len(boxes) + 1, "image_id": len(images), "category_id": CLASSES.index(name)}
            boxes.append({**box, "bbox": [x0, y0, w, h], "area": w * h, "iscrowd": 0})
    kinds = [{"id": i, "name": n} for i, n in enumerate(CLASSES)]
    return {"images": images, "annotations": boxes, "categories": kinds}


def shrink(job):
    src, dst = job
    image = cv2.imread(src)
    h, w = image.shape[:2]
    s = min(1, SIDE / max(h, w))
    W, H = round(w * s), round(h * s)
    if s < 1:  # đổi kiểu thu ảnh ngẫu nhiên để model quen cả ảnh răng cưa lẫn ảnh mịn
        image = cv2.resize(
            image, (W, H), interpolation=random.choice([cv2.INTER_AREA, cv2.INTER_LINEAR, cv2.INTER_CUBIC])
        )
    cv2.imwrite(dst, image, [cv2.IMWRITE_JPEG_QUALITY, 92])
    return W, H


def rescale(data, sizes):
    """Đổi kích thước ảnh và khung trong bộ COCO theo ảnh đã thu nhỏ."""
    ratio = {}
    for image, (w, h) in zip(data["images"], sizes, strict=True):
        ratio[image["id"]] = w / image["width"], h / image["height"]
        image["width"], image["height"] = w, h
    for box in data["annotations"]:
        u, v = ratio[box["image_id"]]
        x, y, w, h = box["bbox"]
        box["bbox"], box["area"] = [x * u, y * v, w * u, h * v], w * u * h * v
    return data


def config(text, size, root):
    """Sửa cấu hình gốc của PP-DocLayout: không lật ảnh, bớt cắt và đổi màu vì trang tự tạo đã có sẵn."""
    batch, lr, epochs, save, workers = PLAN[size]
    text = text.replace("  - RandomFlip: {prob: 0.5}\n", "").replace("datasets/COCO", f"{root}/coco")
    text = text.replace("  - RandomCrop: {}\n", "  - RandomCrop: {prob: 0.6}\n")
    text = text.replace("  - RandomDistort: {}\n", "  - RandomDistort: {count: 2, prob: 0.3}\n")
    text = text.replace("image_dir: images", "image_dir: small", 1)
    for old, new in (
        (r"\nepoch: \d+", f"\nepoch: {epochs}"),
        (r"max_epochs: \d+", f"max_epochs: {epochs}"),
        (r"snapshot_epoch: \d+", f"snapshot_epoch: {save}"),
        (r"use_gpu: \w+", "use_gpu: true"),
        (r"worker_num: \d+", f"worker_num: {workers}"),
        (r"static_assigner_epoch: \d+", "static_assigner_epoch: 0"),
        (r"base_lr: [\d.]+", f"base_lr: {lr}"),
        (r"pretrain_weights: \S+", f"pretrain_weights: {root}/{size}.pdparams"),
        (r"(  batch_size: )\d+(\n  shuffle: true)", rf"\g<1>{batch}\2"),
        (r"log_iter: \d+", "log_iter: 50"),
        (r"save_dir: \S+", f"save_dir: {root}/out_{size}"),
    ):
        text, n = re.subn(old, new, text, count=1)
        if n != 1:
            raise ValueError(f"cấu hình gốc đã đổi, không thấy {old}")
    return text


def main(source, root, held_out):
    data = f"{root}/coco"
    for d in ("images", "small", "annotations"):
        os.makedirs(f"{data}/{d}", exist_ok=True)
    for f in glob.glob(f"{source}/**/anh_*.tar", recursive=True):
        with tarfile.open(f) as tar:
            tar.extractall(f"{data}/images", filter="data")
    pages = {"train": [], "val": []}
    for f in sorted(glob.glob(f"{source}/**/nhan_*.json", recursive=True)):
        side = "val" if os.path.basename(f).startswith(f"nhan_{held_out}_") else "train"
        pages[side] += json.load(open(f, encoding="utf-8"))
    for side, items in pages.items():
        labels = coco(items)
        if side == "train":
            jobs = [(f"{data}/images/{p['f']}", f"{data}/small/{p['f']}") for p in items]
            with Pool() as pool:
                labels = rescale(labels, pool.map(shrink, jobs, 64))
        json.dump(labels, open(f"{data}/annotations/instance_{side}.json", "w", encoding="utf-8"))
        print(side, len(labels["images"]), "trang", len(labels["annotations"]), "vùng")
    for size in PLAN:
        text = open(f"{root}/cfg_{size}.yaml", encoding="utf-8").read()
        open(f"{root}/train_{size}.yaml", "w", encoding="utf-8").write(config(text, size, root))


if __name__ == "__main__":
    main(*sys.argv[1:4])
