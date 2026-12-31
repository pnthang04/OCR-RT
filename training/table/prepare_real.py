"""Chuẩn bị hai bộ bảng có sẵn, ghi cùng định dạng với make_tables.py.

python prepare_real.py wiki <thư mục parquet của VietnameseTableVQA> <thư mục ra>
    ghi that_train.jsonl, that_val.jsonl (lưới ô để make_tables.py vẽ lại) và bang_g*_0 (ảnh gốc, chỉ có nhãn hàng cột)
python prepare_real.py fintab <thư mục FinTabNet.c-Structure đã giải nén> <thư mục ra> <số ảnh train> <số ảnh val>
Tập val của wiki tách theo tên bài, không bài nào nằm ở cả hai tập.
"""

import glob
import io
import json
import multiprocessing as mp
import os
import random
import re
import sys
import tarfile
import zlib

import cv2
import numpy as np
from real import read_html, read_voc
from tables import MAX_TOKENS, photo, tokens

PAD = 24


class Store:
    """Ghi ảnh vào tar và nhãn vào jsonl."""

    def __init__(self, base):
        self.tar, self.txt, self.n = tarfile.open(base + ".tar", "w"), open(base + ".jsonl", "w", encoding="utf-8"), 0

    def add(self, name, image, kind, tok, cells):
        s = min(1, 900 / max(image.shape[:2]))
        if s < 1:
            image = cv2.resize(image, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        data = cv2.imencode(".jpg", image, [1, 88])[1].tobytes()
        info = tarfile.TarInfo(name)
        info.size = len(data)
        self.tar.addfile(info, io.BytesIO(data))
        boxes = [[True, [round(z * s, 1) for z in b] if b else None, None] for b in cells]
        row = {"f": name, "w": image.shape[1], "h": image.shape[0], "kieu": kind, "tokens": tok, "cells": boxes}
        self.txt.write(json.dumps(row, ensure_ascii=False) + "\n")
        self.n += 1

    def close(self):
        self.tar.close()
        self.txt.close()


def wiki(src, out):
    import pyarrow.parquet as pq

    grids, seen, count = {"train": [], "val": []}, set(), {}
    store = {"train": Store(f"{out}/bang_g1_0"), "val": Store(f"{out}/bang_9g_0")}
    r = random.Random("wiki")
    for path in sorted(glob.glob(src + "/**/*.parquet", recursive=True)):
        for batch in pq.ParquetFile(path).iter_batches(64, columns=["qa_id", "image", "text_html"]):
            for x in batch.to_pylist():
                key = zlib.crc32((x["text_html"] or "").strip().strip('"').encode())
                if key in seen:
                    continue
                seen.add(key)
                rows = read_html(x["text_html"] or "")
                count["đọc được" if rows else "bỏ"] = count.get("đọc được" if rows else "bỏ", 0) + 1
                if not rows:
                    continue
                title = re.sub(r"_\d+_\d+$", "", x["qa_id"])
                part = "val" if zlib.crc32(title.encode()) % 12 == 0 else "train"
                grids[part].append(rows)
                tok = tokens(rows)
                image = cv2.imdecode(np.frombuffer(x["image"]["bytes"], np.uint8), 1)
                h, w = image.shape[:2]
                if len(tok) > MAX_TOKENS or h > 3.2 * w:
                    continue
                n = sum(map(len, rows))
                store[part].add(f"g_{key}_0.jpg", image, "goc", tok, [None] * n)
                for k in range(1, 4 if part == "train" else 1):
                    done = photo(r, image, {"table": [0, 0, w, h], "cells": []})
                    if done:
                        store[part].add(f"g_{key}_{k}.jpg", done[0], "goc", tok, [None] * n)
    for part, rows in grids.items():
        with open(f"{out}/that_{part}.jsonl", "w", encoding="utf-8") as f:
            f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in rows)
        store[part].close()
    print("wiki", count, {k: len(v) for k, v in grids.items()}, {k: v.n for k, v in store.items()}, flush=True)


def fin_part(job):
    i, files, images, base = job
    cv2.setNumThreads(1)
    store, bad = Store(base), 0
    for path in files:
        name = os.path.splitext(os.path.basename(path))[0]
        text = open(path, encoding="utf-8").read()
        got = read_voc(text)
        table = re.search(r"<name>table</name>.*?</bndbox>", text, re.S)
        if got is None or table is None or len(tokens(got[0])) > MAX_TOKENS:
            bad += 1
            continue
        box = [float(re.search(rf"<{k}>([\d.\-]+)<", table[0])[1]) for k in ("xmin", "ymin", "xmax", "ymax")]
        # khung của bộ này sát chữ, nhiều ảnh không có lề: thêm lề màu nền để bước cắt không làm mất chữ ở mép
        image = cv2.imread(images[name])
        paper = np.median(image.reshape(-1, 3), axis=0).tolist()
        image = cv2.copyMakeBorder(image, PAD, PAD, PAD, PAD, cv2.BORDER_CONSTANT, value=paper)
        cells = [[[z + PAD for z in b], None] for b in got[1]]
        box = [box[0] + PAD - 5, box[1] + PAD - 5, box[2] + PAD + 5, box[3] + PAD + 5]
        done = photo(random.Random(name), image, {"table": box, "cells": cells})
        if done is None or done[1].count(None) > 0.02 * len(got[1]):
            bad += 1
            continue
        store.add(f"f_{name}.jpg", done[0], "fintab", tokens(got[0]), done[1])
    store.close()
    return i, store.n, bad


def fintab(src, out, train, val):
    images = {
        os.path.splitext(f)[0]: os.path.join(d, f)
        for d, _, fs in os.walk(src)
        for f in fs
        if f.endswith((".jpg", ".png"))
    }
    jobs, n = [], os.cpu_count()
    for part, seed, limit in (("train", "f1", train), ("val", "9f", val)):
        files = [
            f
            for f in sorted(glob.glob(f"{src}/**/{part}/*.xml", recursive=True))
            if os.path.splitext(os.path.basename(f))[0] in images
        ]
        print(part, len(files), "nhãn", len(images), "ảnh", flush=True)
        random.Random(0).shuffle(files)
        jobs += [(f"{seed}_{i}", files[:limit][i::n], images, f"{out}/bang_{seed}_{i}") for i in range(n)]
    with mp.Pool(n) as pool:
        for x in pool.imap_unordered(fin_part, jobs):
            print("fintab", *x, flush=True)


if __name__ == "__main__":
    os.makedirs(sys.argv[3], exist_ok=True)
    if sys.argv[1] == "wiki":
        wiki(*sys.argv[2:4])
    else:
        fintab(*sys.argv[2:4], *map(int, sys.argv[4:6]))
