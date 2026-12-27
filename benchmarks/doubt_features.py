"""Tính các dấu hiệu nghi ngờ của từng dòng: đọc 4 lần, độ tin cậy, âm tiết lạ.

Cách dùng: python doubt_features.py <model.onnx> <bộ chữ> <dòng.pkl> <kết quả.json>
`dòng.pkl`: danh sách (ảnh BGR, nhãn).
"""

import json
import pickle
import sys

import numpy as np
import onnxruntime as ort
from common import ctc, nfc, photo, prep, views
from metrics import end, norm
from rapidfuzz.distance import Levenshtein
from syllable import odd_words


def features(session, chars, image):
    name = session.get_inputs()[0].name
    texts, paths = [], []
    for i, view in enumerate(views(image)):
        probs = session.run(None, {name: prep(view)})[0][0]
        top = np.sort(np.clip(probs, 1e-6, 1), axis=1)[:, -2:]
        texts.append(norm(nfc(ctc(probs, chars)[0])))
        paths.append(float(np.log(top[:, 1]).sum()))
        if i == 0:
            weakest = float(top[:, 1].min())
            unsure = int((top[:, 1] < 0.8).sum())
    odd, mixed = odd_words(texts[0])
    return texts[0], {
        "khac": sum(Levenshtein.distance(end(texts[0]), end(t)) for t in texts[1:]),
        "lan_khac": sum(end(texts[0]) != end(t) for t in texts[1:]),
        "duong_1": -paths[0],
        "duong_4": -sum(paths) / 4,
        "yeu_nhat": 1 - weakest,
        "buoc_yeu": unsure,
        "am_tiet_la": odd,
        "tron_so": mixed,
        "dai": len(texts[0]),
    }


def main():
    model, dictionary, source, target = sys.argv[1:5]
    with open(dictionary, encoding="utf-8") as f:
        chars = f.read().rstrip("\n").split("\n")
    options = ort.SessionOptions()
    options.log_severity_level = 3
    session = ort.InferenceSession(model, options, providers=["CPUExecutionProvider"])
    with open(source, "rb") as f:
        lines = pickle.load(f)
    out = {}
    for condition in ("clean", "photo"):
        rng = np.random.default_rng(0)
        rows = []
        for image, label in lines:
            text, feats = features(session, chars, image if condition == "clean" else photo(image, rng))
            rows.append({"nhan": norm(nfc(label)), "doc": text, **feats})
        out[condition] = rows
    with open(target, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)


if __name__ == "__main__":
    main()
