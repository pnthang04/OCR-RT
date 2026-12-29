"""Chấm model đọc dòng trên MC-OCR 2021: dòng chữ cắt từ ảnh hóa đơn Việt Nam chụp thật.

Dùng toàn bộ phần val, nhãn giữ nguyên như bộ dữ liệu. Cách dùng:
python mcocr.py <thư mục ảnh dòng> <text_recognition_val_data.txt> tên=model.onnx:bộ_chữ [...]
"""

import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
import yaml
from common import ctc, nfc, prep
from metrics import digits, norm, strip_marks
from rapidfuzz.distance import Levenshtein


def read_chars(path):
    with open(path, encoding="utf-8") as f:
        if path.endswith(".yml"):
            return [str(c) for c in yaml.safe_load(f)["PostProcess"]["character_dict"]]
        return f.read().rstrip("\n").split("\n")


def main():
    folder, labels = Path(sys.argv[1]), Path(sys.argv[2])
    rows = [
        r.split("\t", 1)
        for r in labels.read_text(encoding="utf-8").splitlines()
        if "\t" in r
    ]
    data = [
        (cv2.imread(str(folder / Path(name).name)), norm(nfc(text)))
        for name, text in rows
    ]
    missing = sum(im is None for im, _ in data)
    data = [(im, text) for im, text in data if im is not None and text]
    truth = [text for _, text in data]
    total = sum(map(len, truth))
    print(
        f"{len(rows)} nhãn, thiếu ảnh {missing}, chấm {len(data)} dòng, {total} ký tự",
        flush=True,
    )
    draws = np.random.default_rng(0).integers(0, len(data), (1000, len(data)))
    lengths = np.array(list(map(len, truth)))
    out = {"truth": truth}
    for spec in sys.argv[3:]:
        name, paths = spec.split("=", 1)
        model, dictionary = paths.rsplit(":", 1)
        chars = read_chars(dictionary)
        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.log_severity_level = 3
        session = ort.InferenceSession(
            model, options, providers=["CPUExecutionProvider"]
        )
        key = session.get_inputs()[0].name
        pred, times = [], []
        for im, _ in data:
            x = prep(im)
            start = time.perf_counter()
            probs = session.run(None, {key: x})[0][0]
            times.append(time.perf_counter() - start)
            pred.append(norm(nfc(ctc(probs, chars)[0])))
        errors = np.array([Levenshtein.distance(g, p) for g, p in zip(truth, pred)])
        plain = sum(
            Levenshtein.distance(strip_marks(g), strip_marks(p))
            for g, p in zip(truth, pred)
        )
        numeric = [digits(g) != digits(p) for g, p in zip(truth, pred) if digits(g)]
        cer = errors[draws].sum(1) / lengths[draws].sum(1)
        score = {
            "CER": round(100 * errors.sum() / total, 2),
            "CER_khoang_95": [
                round(100 * float(q), 2) for q in np.percentile(cer, [2.5, 97.5])
            ],
            "CER_khong_dau": round(100 * plain / total, 2),
            "dong_dung_het": round(100 * float((errors == 0).mean()), 1),
            "dong_co_so_bi_sai_so": round(100 * float(np.mean(numeric)), 1),
            "ms_moi_dong": round(1000 * float(np.median(times)), 1),
        }
        out[name] = {"score": score, "pred": pred}
        print(name, json.dumps(score, ensure_ascii=False), flush=True)
    Path("mcocr_result.json").write_text(
        json.dumps(out, ensure_ascii=False), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
