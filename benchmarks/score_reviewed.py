"""Chấm lại 400 dòng đầu bằng nhãn đã soát và đo tín hiệu nghi ngờ."""

import json
import os
import unicodedata
import re
import numpy as np
from rapidfuzz.distance import Levenshtein as L

MODEL_RIGHT = [
    3,
    8,
    10,
    19,
    23,
    24,
    37,
    43,
    49,
    62,
    87,
    89,
    101,
    123,
    142,
    145,
    166,
    178,
    180,
    200,
    209,
    230,
    292,
    315,
    322,
    331,
    363,
    394,
]
FIX = {
    4: "+ Tại Điều 11 quy định về Đối tượng và điều kiện áp dụng phương pháp",
    15: "để khắc phục hậu quả hoặc ứng phó với những tình huống có thể tiếp tục xảy ra.",
    32: "- Phòng TTKT1;",
    39: "tăng cường truyền thông phòng bệnh để nâng cao nhận thức, thay đổi hành vi",
    98: "thức tài liệu, hồ sơ, cơ sở dữ liệu đóng gói cứng để được khấu trừ, hoàn thuế",
    124: "Dự án là 78.461 tỷ đồng. Đến nay, đã bố trí cho Dự án trong kế hoạch hàng năm",
    125: "Tài chính hướng dẫn thực hiện công khai ngân sách đối với đơn vị dự toán ngân",
    135: "ương, có thời gian hoàn thành năm 2023 nhưng chưa được tỉnh bố trí vốn đối",
    154: "- Cổng TTĐT TPCT;",
    160: "Luật Tố tụng hành chính năm 2015.",
    176: "+ Tại Điều 9 quy định về thuế suất 0%:",
    193: "qua Ngân hàng Thế giới;",
    253: "nói Việt Nam; Bộ Tài chính; Liên minh Hợp tác xã Việt Nam; Hội Nhà báo Việt",
    254: "- Sổ theo dõi hồ sơ (Mẫu số 06).",
    338: "Chính phủ về giám sát đầu tư vốn nhà nước vào doanh nghiệp; giám sát tài",
    384: "VSL Việt Nam được biết và thực hiện./.",
}
T = str.maketrans({"“": '"', "”": '"', "„": '"', "‘": "'", "’": "'", "–": "-", "—": "-"})


def nz(s):
    return " ".join(unicodedata.normalize("NFC", s).translate(T).replace("…", "...").replace("''", '"').split())


def strip(s):
    return (
        "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c))
        .replace("đ", "d")
        .replace("Đ", "D")
    )


N = 400
R = {}
for c in ("clean", "photo"):
    for m in ("v5vi", "tiny", "tess", "v6m"):
        f = f"out_{m}_{c}.json"
        if os.path.exists(f):
            R[m, c] = json.load(open(f))
gt = R["v5vi", "clean"]["gt"][:N]
pv = R["v5vi", "clean"]["pred"]
for i in MODEL_RIGHT:
    gt[i] = pv[i]
for i, s in FIX.items():
    gt[i] = s
gt = [nz(g) for g in gt]
json.dump(gt, open("gt400_reviewed.json", "w"), ensure_ascii=False, indent=0)


def end(s):
    return re.sub(r"[\s.,;:!?…]+$", "", s)


def auc(s, b):
    p, n = s[b], s[~b]
    return (
        float(np.mean([(p[:, None] < n).mean() + 0.5 * (p[:, None] == n).mean()]))
        if len(p) and len(n)
        else float("nan")
    )


def cap(s, b, f=0.2):
    o = np.argsort(s, kind="stable")
    return b[o[: round(len(o) * f)]].sum() / b.sum()


rng = np.random.default_rng(0)
for (m, c), d in R.items():
    P = [nz(p) for p in d["pred"][:N]]
    G = gt[: len(P)]
    n = sum(map(len, G))
    E = np.array([L.distance(g, p) for g, p in zip(G, P)])
    dg = [(g, p) for g, p in zip(G, P) if re.search(r"\d", g)]
    def D(s):
        return re.findall(r"\d", s)
    print(
        f"\n{m:5s} {c:5s} n={len(P)} CER {E.sum() / n * 100:.2f} | bỏ dấu {sum(L.distance(strip(g), strip(p)) for g, p in zip(G, P)) / n * 100:.2f} | dòng sai {np.mean(E > 0) * 100:.1f}% | sai, không tính dấu câu cuối {np.mean([end(g) != end(p) for g, p in zip(G, P)]) * 100:.1f}% | dòng có số bị sai số {np.mean([D(g) != D(p) for g, p in dg]) * 100:.1f}% ({len(dg)})"
    )
    if m == "tiny":
        continue
    b = np.array([end(g) != end(p) for g, p in zip(G, P)])
    S = {"min": np.array(d["min"][: len(P)]), "mean": np.array(d["mean"][: len(P)])}
    if (("tiny", c)) in R:
        t = [nz(p) for p in R["tiny", c]["pred"][: len(P)]]
        def q(s):
            return re.sub(r"\s", "", end(strip(s)))
        dis = np.array([L.distance(q(a), q(b_)) for a, b_ in zip(P, t)])
        S["bất đồng tiny"] = -dis.astype(float)
        S["bất đồng + min"] = S["min"] - 1.0 * np.minimum(dis, 3)
    for k, s in S.items():
        bs = [cap(s[i], b[i]) for i in (rng.integers(0, len(b), len(b)) for _ in range(500)) if b[i].sum()]
        print(
            f"   {k:16s} AUC {auc(s, b):.3f} | xem 20% dòng bắt {cap(s, b) * 100:.0f}% dòng sai [{np.percentile(bs, 2.5) * 100:.0f}-{np.percentile(bs, 97.5) * 100:.0f}] | tối đa có thể {min(1, 0.2 / b.mean()) * 100:.0f}%"
        )
print("\n== đọc 4 lần với ảnh biến đổi nhẹ (v5vi)")


def rk(x):
    return np.argsort(np.argsort(x, kind="stable"), kind="stable") / len(x)


for c in ("clean", "photo"):
    if not os.path.exists(f"tta_{c}.json"):
        continue
    A = json.load(open(f"tta_{c}.json"))
    P = [nz(a[0]["t"]) for a in A]
    b = np.array([end(g) != end(p) for g, p in zip(gt, P)])
    dis = np.array([sum(L.distance(end(P[i]), end(nz(v["t"]))) for v in a[1:]) for i, a in enumerate(A)]).astype(float)
    path = np.array([a[0]["path"] for a in A])
    allp = np.array([sum(v["path"] for v in a) for a in A])
    mt = np.array([a[0]["mint"] for a in A])
    print(
        f"{c}: dòng sai {b.mean() * 100:.1f}% | bất đồng ở {np.mean(dis > 0) * 100:.0f}% số dòng, bắt {b[dis > 0].sum() / b.sum() * 100:.0f}% dòng sai"
    )
    for k, s in {
        "path 1 lần": path,
        "min mọi bước": mt,
        "path 4 lần": allp,
        "bất đồng": -dis,
        "bất đồng rồi path": -dis + rk(path),
        "TB hạng": rk(-dis + 1e-3 * rk(path)) + rk(path),
    }.items():
        bs = [cap(s[i], b[i]) for i in (rng.integers(0, len(b), len(b)) for _ in range(500))]
        print(
            f"   {k:18s} AUC {auc(s, b):.3f} | 20% dòng bắt {cap(s, b) * 100:.0f}% [{np.percentile(bs, 2.5) * 100:.0f}-{np.percentile(bs, 97.5) * 100:.0f}] | tối đa {min(1, 0.2 / b.mean()) * 100:.0f}% | 30%: {cap(s, b, 0.3) * 100:.0f}%"
        )
