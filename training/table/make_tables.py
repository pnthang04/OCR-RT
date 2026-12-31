"""Tạo ảnh bảng kèm nhãn: python make_tables.py <van.json> <thư mục ra> <hạt giống> <số bảng mỗi tiến trình> [số phút]
[bang_that.jsonl].

van.json là danh sách đoạn văn tiếng Việt, giống training/layout/make_pages.py. Mỗi tiến trình ghi bang_<hạt>_<i>.tar và
bang_<hạt>_<i>.jsonl; có bang_that.jsonl (lưới ô do prepare_real.py ghi) thì vẽ lại bảng thật thay vì bảng ngẫu nhiên. Mỗi dòng nhãn gồm f, w, h, kieu, tokens và cells = [có chữ, khung ô, khung chữ].
"""

import io
import json
import multiprocessing as mp
import os
import random
import sys
import tarfile
import time


def work(i, words, out, seed, limit, stop, real):
    import cv2
    import numpy as np
    from playwright.sync_api import sync_playwright
    from real import window
    from tables import COLLECT, MAX_TOKENS, draw, photo, table, tokens
    from pages import Words

    cv2.setNumThreads(1)
    v = Words(json.load(open(words, encoding="utf-8")))
    base = f"{out}/bang_{seed}_{i}"
    grids = [json.loads(x) for x in open(real, encoding="utf-8")] if real else []
    made = bad = 0
    with (
        tarfile.open(base + ".tar", "w") as tar,
        open(base + ".jsonl", "w", encoding="utf-8") as f,
        sync_playwright() as p,
    ):
        browser = p.chromium.launch()
        tab = browser.new_page()
        for n in range(1, limit + 1):
            if time.time() > stop:
                break
            if n % 400 == 0:  # tránh trình duyệt phình bộ nhớ
                tab.close()
                tab = browser.new_page()
            r = random.Random(f"bang/{seed}/{i}/{n}")
            if grids:
                rows, kind = window(r, r.choice(grids), r.choice([6, 10, 16, 24, 36])), "wiki"
                blank = rows and any(not any(c["text"] for c in row) for row in rows)  # hàng trống trơn
                if not rows or blank or len(tokens(rows)) > MAX_TOKENS:
                    bad += 1
                    continue
                page, w = draw(r, v, rows)
            else:
                page, rows, kind, w = table(r, v)
            tab.set_viewport_size({"width": w, "height": 600})
            tab.set_content(page)
            found = tab.evaluate(COLLECT)
            image = cv2.imdecode(np.frombuffer(tab.screenshot(full_page=True, type="jpeg", quality=92), np.uint8), 1)
            cells = [c for row in rows for c in row]
            done = photo(r, image, found)
            if done is None or len(cells) != len(found["cells"]) or done[1].count(None) > 0.02 * len(cells):
                bad += 1
                continue
            image, outer, text = done
            s = min(1, 900 / max(image.shape[:2]))
            if s < 1:
                image = cv2.resize(image, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
            data = cv2.imencode(".jpg", image, [1, 88])[1].tobytes()
            info = tarfile.TarInfo(f"{seed}_{i}_{n:05d}.jpg")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
            boxes = [
                [bool(c["text"]), *([round(z * s, 1) for z in b] if b else None for b in q)]
                for c, *q in zip(cells, outer, text)
            ]
            row = {
                "f": info.name,
                "w": image.shape[1],
                "h": image.shape[0],
                "kieu": kind,
                "tokens": tokens(rows),
                "cells": boxes,
            }
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            made += 1
            if n % 500 == 0:
                print(i, n, "bo", bad, flush=True)
        browser.close()
    print("xong", i, made, "bo", bad, flush=True)


if __name__ == "__main__":
    words, out, seed, limit = sys.argv[1:5]
    stop = time.time() + 60 * float(sys.argv[5] if len(sys.argv) > 5 else 600)
    real = sys.argv[6] if len(sys.argv) > 6 else None
    os.makedirs(out, exist_ok=True)
    ctx = mp.get_context("spawn")
    jobs = [ctx.Process(target=work, args=(i, words, out, seed, int(limit), stop, real)) for i in range(os.cpu_count())]
    for j in jobs:
        j.start()
    for j in jobs:
        j.join()
    sys.exit(max(j.exitcode for j in jobs))
