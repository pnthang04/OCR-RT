import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "training" / "layout"))
from pages import CLASSES, Words, degrade, page
from prepare import coco, rescale

WORDS = Words(["Một đoạn văn tiếng Việt đủ dài để cắt ra nhiều cụm từ khác nhau cho trang thử."])


def test_same_seed_gives_the_same_page():
    assert page(random.Random(3), WORDS) == page(random.Random(3), WORDS)


def test_boxes_follow_the_warped_picture():
    image = np.full((400, 300, 3), 255, np.uint8)
    image[100:200, 50:250] = 0
    for seed in range(12):
        out, boxes = degrade(random.Random(seed), image.copy(), [["table", [50, 100, 250, 200]]], 0.5)
        for name, (x0, y0, x1, y1) in boxes:
            assert name == "table"
            assert 0 <= x0 < x1 <= out.shape[1] and 0 <= y0 < y1 <= out.shape[0]
            inside = out[int(y0) + 12 : int(y1) - 12, int(x0) + 12 : int(x1) - 12]
            assert np.median(inside) < 110


def test_coco_boxes_shrink_with_the_picture():
    data = coco([{"f": "a.jpg", "w": 100, "h": 200, "k": [["text", [10, 20, 30, 60]]]}])
    box = rescale(data, [(50, 100)])["annotations"][0]
    assert box["bbox"] == [5, 10, 10, 20] and box["area"] == 200
    assert box["category_id"] == CLASSES.index("text")
