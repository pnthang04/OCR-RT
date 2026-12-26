"""Giai đoạn 1: chấm các bộ đọc dòng có sẵn và xem điểm tin cậy có báo trước lỗi không."""

import json
import sys
import time
import unicodedata
import numpy as np
import cv2
import pyarrow.parquet as pq
import onnxruntime as ort
import yaml
from common import ctc, load, nfc, photo, prep
from rapidfuzz.distance import Levenshtein as L

which, cond, N = sys.argv[1], sys.argv[2], int(sys.argv[3])


t = pq.read_table("test.parquet").to_pylist()[:N]
rng = np.random.default_rng(0)


ims = [load(r["image"]["bytes"]) for r in t]
if cond == "photo":
    ims = [photo(i, rng) for i in ims]
gts = [nfc(r["text"]) for r in t]


preds, confs, times = [], [], []
if which == "tess":
    import pytesseract

    for im in ims:
        im = cv2.copyMakeBorder(im, 10, 10, 10, 10, cv2.BORDER_REPLICATE)
        s = time.time()
        d = pytesseract.image_to_data(im, lang="vie", config="--psm 7 --oem 1", output_type=pytesseract.Output.DICT)
        times.append(time.time() - s)
        ws = [(w, float(c) / 100) for w, c in zip(d["text"], d["conf"]) if w.strip()]
        preds.append(nfc(" ".join(w for w, _ in ws)))
        confs.append([c for _, c in ws] or [0.0])
else:
    if which == "v5vi":
        m, chars = "v5vi/ppocrv5_vi_rec.onnx", open("v5vi/vi_dict.txt", encoding="utf-8").read().split("\n")[:926]
    else:
        m, chars = (
            f"{which}.onnx",
            [str(c) for c in yaml.safe_load(open(f"{which}.yml", encoding="utf-8"))["PostProcess"]["character_dict"]],
        )
    o = ort.SessionOptions()
    o.intra_op_num_threads = 2
    S = ort.InferenceSession(m, o, providers=["CPUExecutionProvider"])
    n = S.get_inputs()[0].name
    for im in ims:
        x = prep(im)
        s = time.time()
        p = S.run(None, {n: x})[0][0]
        times.append(time.time() - s)
        a, c = ctc(p, chars)
        preds.append(nfc(a))
        confs.append(c or [0.0])


def strip(s):
    return (
        "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c))
        .replace("đ", "d")
        .replace("Đ", "D")
    )


E = np.array([L.distance(g, p) for g, p in zip(gts, preds)])
n = np.array([len(g) for g in gts])
bad = E > 0
base = sum(L.distance(strip(g), strip(p)) for g, p in zip(gts, preds))


def cap(score, f=0.2):
    o = np.argsort(score, kind="stable")
    return bad[o[: int(len(o) * f)]].sum() / max(1, bad.sum())


def auc(score):
    r = np.argsort(np.argsort(score))
    b = bad
    return 1 - (r[b].sum() - b.sum() * (b.sum() - 1) / 2) / max(1, b.sum() * (~b).sum())


mn = np.array([min(c) for c in confs])
me = np.array([np.mean(c) for c in confs])
wrong = min(1, 0.2 / max(bad.mean(), 1e-9))
dg = [(g, p) for g, p in zip(gts, preds) if any(c.isdigit() for c in g)]
def D(s):
    return [c for c in s if c.isdigit()]
r = dict(
    model=which,
    cond=cond,
    lines=len(gts),
    CER=round(E.sum() / n.sum() * 100, 2),
    CER_khong_dau=round(base / n.sum() * 100, 2),
    dong_sai=round(bad.mean() * 100, 1),
    sai_so=round(np.mean([D(g) != D(p) for g, p in dg]) * 100, 1),
    AUC_min=round(auc(mn), 3),
    AUC_mean=round(auc(me), 3),
    bat_loi_20_min=round(cap(mn) * 100, 1),
    bat_loi_20_mean=round(cap(me) * 100, 1),
    toi_da_20=round(wrong * 100, 1),
    ms=round(np.median(times) * 1000, 1),
)
print(json.dumps(r, ensure_ascii=False))
json.dump(
    dict(r=r, gt=gts, pred=preds, min=mn.tolist(), mean=me.tolist()),
    open(f"out_{which}_{cond}.json", "w"),
    ensure_ascii=False,
)
