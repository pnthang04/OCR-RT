"""Giai đoạn 1: chấm các bộ đọc dòng có sẵn và xem điểm tin cậy có báo trước lỗi không."""

import json
import sys
import numpy as np
import pyarrow.parquet as pq
import onnxruntime as ort
from common import ctc, load, nfc, photo, prep, views

cond, N = sys.argv[1], 1000
which = "v5vi"


t = pq.read_table("test.parquet").to_pylist()[:N]
rng = np.random.default_rng(0)


ims = [load(r["image"]["bytes"]) for r in t]
if cond == "photo":
    ims = [photo(i, rng) for i in ims]
gts = [nfc(r["text"]) for r in t]


ims = ims[:400]
chars = open("v5vi/vi_dict.txt", encoding="utf-8").read().split("\n")[:926]
o = ort.SessionOptions()
o.intra_op_num_threads = 2
S = ort.InferenceSession("v5vi/ppocrv5_vi_rec.onnx", o, providers=["CPUExecutionProvider"])
n = S.get_inputs()[0].name


out = []
for im in ims:
    r = []
    for v in views(im):
        p = S.run(None, {n: prep(v)})[0][0]
        m = np.clip(p.max(1), 1e-6, 1)
        r.append(dict(t=nfc(ctc(p, chars)[0]), path=float(np.log(m).sum()), mint=float(m.min())))
    out.append(r)
json.dump(out, open(f"tta_{cond}.json", "w"), ensure_ascii=False)
print("XONG", cond)
