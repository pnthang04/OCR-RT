"""Giai đoạn 1: chấm các bộ đọc dòng có sẵn và xem điểm tin cậy có báo trước lỗi không."""

import json
import sys
import unicodedata
import numpy as np
import cv2
import pyarrow.parquet as pq
import onnxruntime as ort

cond, N = sys.argv[1], 1000
which = "v5vi"


def nfc(s):
    return " ".join(unicodedata.normalize("NFC", s).replace("\u00d0", "\u0110").replace("\u00f0", "\u0111").split())


t = pq.read_table("test.parquet").to_pylist()[:N]
rng = np.random.default_rng(0)


def load(b):
    return cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)


def photo(im):
    """Giả lập ảnh chụp: nghiêng, phối cảnh, mất nét, bóng đổ, nhiễu, JPEG."""
    h, w = im.shape[:2]
    p = int(h * 0.25)
    im = cv2.copyMakeBorder(im, p, p, p, p, cv2.BORDER_REPLICATE)
    H, W = im.shape[:2]

    def j(s):
        return rng.uniform(-s, s)

    a = np.tan(np.radians(j(0.6))) * W / 2
    src = np.float32([[0, 0], [W, 0], [W, H], [0, H]])
    d = H * 0.06
    dst = src + np.float32([[j(d), j(d) - a], [j(d), j(d) + a], [j(d), j(d) + a], [j(d), j(d) - a]])
    im = cv2.warpPerspective(im, cv2.getPerspectiveTransform(src, dst), (W, H), borderMode=cv2.BORDER_REPLICATE)
    s = rng.uniform(0.5, 0.8)
    im = cv2.resize(cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA), (W, H))
    im = cv2.GaussianBlur(im, (0, 0), rng.uniform(0.4, 1.1)).astype(np.float32)
    im *= np.linspace(rng.uniform(0.5, 1), rng.uniform(0.6, 1), W)[None, :, None]
    im += rng.normal(0, rng.uniform(2, 8), im.shape)
    return cv2.imdecode(
        cv2.imencode(".jpg", np.clip(im, 0, 255).astype(np.uint8), [1, int(rng.integers(35, 75))])[1], 1
    )


ims = [load(r["image"]["bytes"]) for r in t]
if cond == "photo":
    ims = [photo(i) for i in ims]
gts = [nfc(r["text"]) for r in t]


def ctc(p, chars):
    k = p.argmax(1)
    c = p.max(1)
    out, cf = [], []
    for i, q in enumerate(k):
        if q and (i == 0 or k[i - 1] != q):
            out.append(chars[q - 1] if q - 1 < len(chars) else " ")
            cf.append(float(c[i]))
    return "".join(out), cf


def prep(im, h=48):
    w = max(16, int(round(im.shape[1] * h / im.shape[0])))
    w = min(w, 3200)
    x = cv2.resize(im, (w, h))
    return ((x.astype(np.float32) / 255 - 0.5) / 0.5).transpose(2, 0, 1)[None]


ims = ims[:400]
chars = open("v5vi/vi_dict.txt", encoding="utf-8").read().split("\n")[:926]
o = ort.SessionOptions()
o.intra_op_num_threads = 2
S = ort.InferenceSession("v5vi/ppocrv5_vi_rec.onnx", o, providers=["CPUExecutionProvider"])
n = S.get_inputs()[0].name


def views(im):
    h, w = im.shape[:2]
    yield im
    yield cv2.resize(im, (max(8, int(w * 0.92)), h))
    yield cv2.copyMakeBorder(im, max(1, h // 14), max(1, h // 14), h // 8, h // 8, cv2.BORDER_REPLICATE)
    yield cv2.GaussianBlur(im, (0, 0), max(0.5, h / 70))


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
