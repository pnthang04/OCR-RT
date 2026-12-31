"""Tạo trang và khung vùng: python make_pages.py <van.json> <thư mục ra> <hạt giống> <số trang mỗi tiến trình> [số phút].

van.json là danh sách đoạn văn tiếng Việt (bản đã train lấy từ Wikipedia tiếng Việt). Cần playwright kèm chromium, opencv và
các phông trong FONTS của pages.py. Mỗi tiến trình ghi anh_<hạt>_<i>.tar và nhan_<hạt>_<i>.json.
Lần train 31/12/2026: hạt 1 và 2, 4.000 trang mỗi tiến trình, 8 tiến trình; hạt 9 với 200 trang mỗi tiến trình làm tập theo dõi.
"""

import io
import json
import multiprocessing as mp
import os
import random
import sys
import tarfile
import time


def work(i, words, out, seed, limit, stop):
    import cv2
    import numpy as np
    from pages import COLLECT, Words, degrade, page
    from playwright.sync_api import sync_playwright

    cv2.setNumThreads(1)
    v = Words(json.load(open(words, encoding="utf-8")))
    labels = []
    with tarfile.open(f"{out}/anh_{seed}_{i}.tar", "w") as tar, sync_playwright() as p:
        browser = p.chromium.launch()
        tab = browser.new_page()
        for n in range(1, limit + 1):
            if time.time() > stop:
                break
            if n % 400 == 0:  # tránh trình duyệt phình bộ nhớ
                tab.close()
                tab = browser.new_page()
            name = f"{seed}_{i}_{n:05d}.jpg"
            r = random.Random(f"{seed}/{i}/{n}")
            html, w, h, kind = page(r, v)
            tab.set_viewport_size({"width": w, "height": h})
            tab.set_content(html)
            boxes = tab.evaluate(COLLECT)
            image = cv2.imdecode(np.frombuffer(tab.screenshot(type="jpeg", quality=90), np.uint8), 1)
            level = 0 if r.random() < 0.3 else r.uniform(0.15, 1)
            image, boxes = degrade(r, image, boxes, level)
            s = min(1, 1100 / max(image.shape[:2]))
            if s < 1:
                image = cv2.resize(image, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
            if len(boxes) < 2:
                continue
            data = cv2.imencode(".jpg", image, [1, 85])[1].tobytes()
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
            k = [[c, [round(z * s, 1) for z in b]] for c, b in boxes]
            size = {"w": image.shape[1], "h": image.shape[0]}
            labels.append({"f": name, **size, "kieu": kind, "muc": round(level, 2), "k": k})
        browser.close()
    json.dump(labels, open(f"{out}/nhan_{seed}_{i}.json", "w", encoding="utf-8"), ensure_ascii=False)
    print("xong", i, len(labels), flush=True)


if __name__ == "__main__":
    words, out, seed, limit = sys.argv[1:5]
    stop = time.time() + 60 * float(sys.argv[5] if len(sys.argv) > 5 else 600)
    os.makedirs(out, exist_ok=True)
    ctx = mp.get_context("spawn")
    jobs = [ctx.Process(target=work, args=(i, words, out, seed, int(limit), stop)) for i in range(os.cpu_count())]
    for j in jobs:
        j.start()
    for j in jobs:
        j.join()
