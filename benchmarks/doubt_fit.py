"""Chọn cách ghép dấu hiệu nghi ngờ trên tập val, rồi chấm một lần trên tập test.

Cách dùng: python doubt_fit.py <val.json> <test.json> <dòng val đọc bằng model khác.json> [trọng số.json]
Nhãn val chưa được soát: dòng mà hai model đọc giống nhau nhưng khác nhãn được coi là sai nhãn và bị bỏ.
"""

import json
import sys

import numpy as np
from metrics import end, share_caught

SETS = {
    "đọc 4 lần": ["khac"],
    "tin cậy 1 lần": ["duong_1", "yeu_nhat", "buoc_yeu"],
    "tin cậy 4 lần": ["duong_4"],
    "đọc 4 lần + tin cậy": ["khac", "lan_khac", "duong_1", "duong_4", "yeu_nhat", "buoc_yeu"],
    "ghép tất cả": ["khac", "lan_khac", "duong_1", "duong_4", "yeu_nhat", "buoc_yeu", "am_tiet_la", "tron_so", "dai"],
}


def matrix(rows, names):
    raw = {k: np.array([r[k] for r in rows], float) for k in names}
    return np.stack([v if k in ("yeu_nhat", "dai") else np.log1p(np.maximum(v, 0) * 10) for k, v in raw.items()], axis=1)


def fit(x, y, l2=1.0, steps=60):
    """Hồi quy logistic giải bằng Newton. Trả về trung bình, độ lệch, trọng số."""
    mean, std = x.mean(0), x.std(0) + 1e-9
    z = np.c_[(x - mean) / std, np.ones(len(x))]
    w, penalty = np.zeros(z.shape[1]), np.r_[np.full(x.shape[1], l2), 1e-6]
    for _ in range(steps):
        p = 1 / (1 + np.exp(-np.clip(z @ w, -30, 30)))
        hessian = (z * (p * (1 - p))[:, None]).T @ z + np.diag(penalty)
        w -= np.linalg.solve(hessian, z.T @ (p - y) + penalty * w)
    return mean, std, w


def predict(model, x):
    mean, std, w = model
    return np.c_[(x - mean) / std, np.ones(len(x))] @ w


def wrong(rows):
    return np.array([end(r["nhan"]) != end(r["doc"]) for r in rows])


def main():
    val, test, other = (json.load(open(p, encoding="utf-8")) for p in sys.argv[1:4])
    keep = [
        i
        for i, r in enumerate(val["clean"])
        if end(r["nhan"]) == end(r["doc"]) or end(other[i]) != end(r["doc"])
    ]
    print(f"val: giữ {len(keep)}/{len(val['clean'])} dòng sau khi bỏ dòng nghi sai nhãn")
    val = {c: [rows[i] for i in keep] for c, rows in val.items()}
    print("dòng sai:", {f"{s} {c}": round(100 * wrong(d[c]).mean(), 1) for s, d in (("val", val), ("test", test)) for c in d})
    folds = np.random.default_rng(0).integers(0, 5, len(keep))
    y = np.r_[wrong(val["clean"]), wrong(val["photo"])].astype(float)
    best, scores = None, {}
    for name, columns in SETS.items():
        x = {c: matrix(val[c], columns) for c in val}
        both, guess = np.r_[x["clean"], x["photo"]], np.zeros(2 * len(keep))
        for k in range(5):  # cùng một dòng, bản scan và bản giả lập chụp luôn nằm chung một phần
            held = np.r_[folds, folds] == k
            guess[held] = predict(fit(both[~held], y[~held]), both[held])
        half = len(keep)
        rng = np.random.default_rng(0)
        got = [share_caught(-g, w.astype(bool), rng)[0] for g, w in ((guess[:half], y[:half]), (guess[half:], y[half:]))]
        scores[name] = sum(got) / 2
        print(f"val, kiểm tra chéo | {name:22s} scan {got[0]:5.1f}% | giả lập chụp {got[1]:5.1f}%")
    best = max(scores, key=scores.get)
    print("chọn trên val:", best)
    for name in dict.fromkeys(["đọc 4 lần", best]):
        model = fit(np.r_[matrix(val["clean"], SETS[name]), matrix(val["photo"], SETS[name])], y)
        for c in test:
            w, g = wrong(test[c]), predict(model, matrix(test[c], SETS[name]))
            ceiling = min(100, 20 / w.mean())
            print(f"TEST | {name:22s} {c:5s} xem 20% bắt {share_caught(-g, w, np.random.default_rng(0))} | tối đa {ceiling:.0f}%")
    if len(sys.argv) > 4:
        mean, std, weights = model
        out = {"dau_hieu": SETS[best], "trung_binh": mean.tolist(), "do_lech": std.tolist(), "trong_so": weights.tolist()}
        with open(sys.argv[4], "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
