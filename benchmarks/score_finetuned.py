"""Chấm một model đọc dòng trên 400 dòng đã soát: CER, tốc độ và khả năng tự phát hiện dòng sai.

Cách dùng: python score_finetuned.py <model.onnx> <bộ chữ .txt|.yml> <gt400_reviewed.json> <test.parquet> [kết quả.json]
"""

import json
import sys
import time

import cv2
import numpy as np
import onnxruntime as ort
import pyarrow.parquet as pq
import yaml
from common import ctc, load, nfc, photo, prep, views
from metrics import digits, end, norm, share_caught, strip_marks
from rapidfuzz.distance import Levenshtein


def read_chars(path):
    with open(path, encoding="utf-8") as f:
        if path.endswith(".yml"):
            return [str(c) for c in yaml.safe_load(f)["PostProcess"]["character_dict"]]
        return f.read().rstrip("\n").split("\n")


def main():
    model, dictionary, labels, parquet = sys.argv[1:5]
    chars = read_chars(dictionary)
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.log_severity_level = 3
    session = ort.InferenceSession(model, options, providers=["CPUExecutionProvider"])
    name = session.get_inputs()[0].name
    with open(labels, encoding="utf-8") as f:
        truth = json.load(f)
    table = pq.read_table(parquet).slice(0, len(truth)).to_pylist()
    lines = [load(row["image"]["bytes"]) for row in table]
    cv2.setNumThreads(1)
    result = {"model": model}
    for condition in ("clean", "photo"):
        rng = np.random.default_rng(0)
        images = lines if condition == "clean" else [photo(im, rng) for im in lines]
        reads, times = [], []
        for im in images:
            texts = []
            for i, view in enumerate(views(im)):
                x = prep(view)
                start = time.perf_counter()
                probs = session.run(None, {name: x})[0][0]
                if i == 0:
                    times.append(time.perf_counter() - start)
                texts.append(norm(nfc(ctc(probs, chars)[0])))
            reads.append(texts)
        pred = [r[0] for r in reads]
        errors = np.array([Levenshtein.distance(g, p) for g, p in zip(truth, pred)])
        total = sum(map(len, truth))
        wrong = np.array([end(g) != end(p) for g, p in zip(truth, pred)])
        differ = np.array([sum(Levenshtein.distance(end(r[0]), end(v)) for v in r[1:]) for r in reads])
        numeric = [digits(g) != digits(p) for g, p in zip(truth, pred) if digits(g)]
        rng = np.random.default_rng(0)
        cer = [
            errors[i].sum() / sum(len(truth[k]) for k in i)
            for i in (rng.integers(0, len(truth), len(truth)) for _ in range(500))
        ]
        caught = share_caught(-differ.astype(float), wrong, rng)
        no_marks = sum(Levenshtein.distance(strip_marks(g), strip_marks(p)) for g, p in zip(truth, pred))
        result[condition] = {
            "CER": round(100 * errors.sum() / total, 2),
            "CER_khoang_95": [round(100 * float(q), 2) for q in np.percentile(cer, [2.5, 97.5])],
            "CER_khong_dau": round(100 * no_marks / total, 2),
            "dong_sai": round(100 * wrong.mean(), 1),
            "dong_co_so_bi_sai_so": round(100 * float(np.mean(numeric)), 1),
            "xem_20_phan_tram_bat_duoc": caught,
            "ti_le_dong_bi_danh_dau": round(100 * float((differ > 0).mean()), 1),
            "danh_dau_bat_duoc": round(100 * float((differ > 0)[wrong].mean()), 1) if wrong.any() else None,
            "ms_moi_dong": round(1000 * float(np.median(times)), 1),
        }
        result[f"pred_{condition}"] = pred
        print(condition, json.dumps(result[condition], ensure_ascii=False), flush=True)
    if len(sys.argv) > 5:
        with open(sys.argv[5], "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
