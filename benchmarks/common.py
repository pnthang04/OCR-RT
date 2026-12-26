"""Phần dùng chung của các script chấm điểm: đọc ảnh, giả lập ảnh chụp, giải mã CTC, bốn cách nhìn một dòng."""

import unicodedata

import cv2
import numpy as np


def nfc(s):
    return " ".join(unicodedata.normalize("NFC", s).replace("\u00d0", "\u0110").replace("\u00f0", "\u0111").split())


def load(b):
    return cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)


def photo(im, rng):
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


def views(im):
    h, w = im.shape[:2]
    yield im
    yield cv2.resize(im, (max(8, int(w * 0.92)), h))
    yield cv2.copyMakeBorder(im, max(1, h // 14), max(1, h // 14), h // 8, h // 8, cv2.BORDER_REPLICATE)
    yield cv2.GaussianBlur(im, (0, 0), max(0.5, h / 70))
