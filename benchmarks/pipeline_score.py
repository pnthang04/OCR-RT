# ruff: noqa: E402, E731, E741
"""Điểm MDPBench và mức chênh khi tắt từng model. Cách dùng: pipeline_score.py <thư mục có full/ và mdp/> [tên cấu hình, cách nhau dấu phẩy]. Công thức tính 0."""

import json
import os
import re
import sys
import collections
import numpy as np

B = "data/phase6/bench6b/"
F = sys.argv[1].rstrip("/") + "/"
gt = json.load(open(B + "md_vi.json", encoding="utf-8"))
full = lambda g: os.path.basename(g["page_info"]["image_path"])
ids = [full(g) for g in gt]
st = {os.path.splitext(i)[0]: i for i in ids}
cat = {full(g): collections.Counter(d["category_type"] for d in g["layout_dets"] if not d.get("ignore")) for g in gt}
photo = {i: not re.fullmatch(r"vi_[a-z]+_\d+", os.path.splitext(i)[0]) for i in ids}
rot = {i for i in ids if photo[i] and re.search(r"_(down|right|left)(_|\.)", i)}
grp = collections.defaultdict(list)
for i in ids:
    grp[re.match(r"vi_[a-z]+_\d+", i)[0]].append(i)
G = list(grp)
rng = np.random.default_rng(0)
J = [[i for g in rng.integers(0, len(G), len(G)) for i in grp[G[g]]] for _ in range(1000)]


def load(d, n):
    f = lambda s: json.load(open(f"{d}{n}_result_{s}.json", encoding="utf-8"))
    try:
        ed, td = f("text_block_All_per_page_edit"), f("table_All_per_table_TEDS")
    except FileNotFoundError as e:
        return print("THIEU", n, e.filename[-60:])
    try:
        fe = f("display_formula_All_per_page_edit")
        fe = {st[k]: v for k, v in fe.items() if k in st}
    except FileNotFoundError:
        fe = {}
    ed = {st[k]: v for k, v in ed.items() if k in st}
    tab = collections.defaultdict(list)
    for k, v in td.items():
        tab[st[re.sub(r"_\[\d+\]$", "", k)]].append(v["TEDS"])
    r = {}
    for i in ids:
        t = []
        if i in ed:
            t.append(max(0, 1 - ed[i]))
        if i in tab:
            t.append(np.mean(tab[i]))
        if cat[i]["equation_isolated"]:
            t.append(0)
        r[i] = (
            100 * np.mean(t) if t else np.nan,
            100 * max(0, 1 - ed[i]) if i in ed else np.nan,
            100 * np.mean(tab[i]) if i in tab else np.nan,
            100 * max(0, 1 - fe[i]) if i in fe else np.nan,
        )
    return r, len(td)


V = {"ViLiteOCR": load(B + "mdp/", "ViLiteOCR"), "PP-OCRv5": load(B + "mdp/", "PP-OCRv5")}
NAMES = (
    sys.argv[2].split(",")
    if len(sys.argv) > 2
    else [
        "du",
        "co_bieu_do",
        "bo_tim_o",
        "bo_bang",
        "bo_chinh_cong",
        "bo_xoay_trang",
        "bo_xoay_dong",
        "bo_cong_thuc",
        "bo_con_dau",
    ]
)
for n in NAMES:
    V[n] = load(F + "mdp/", n)
m = lambda r, k, s: float(np.nanmean([r[i][k] for i in s]))


def ci(a, b, k, s=None):
    s = set(s or ids)
    d = [m(a, k, [i for i in j if i in s]) - m(b, k, [i for i in j if i in s]) for j in J]
    q = np.nanpercentile(d, [2.5, 97.5])
    return "%+.1f [%+.1f, %+.1f]" % (m(a, k, s) - m(b, k, s), *q)


dg = [i for i in ids if not photo[i]]
ph = [i for i in ids if photo[i]]
print(
    "so",
    len(dg),
    "chup",
    len(ph),
    "xoay",
    len(rot),
    "tai lieu",
    len(G),
    "trang co bang",
    sum(c["table"] > 0 for c in cat.values()),
)
v0 = V["ViLiteOCR"][0]
du = (V.get("du") or V.get("bo_con_dau") or V[NAMES[0]])[0]
for n, x in V.items():
    if not x:
        continue
    r = x[0]
    print(
        n.ljust(14),
        "tong %.1f" % m(r, 0, ids),
        "so %.1f chup %.1f" % (m(r, 0, dg), m(r, 0, ph)),
        "| chu %.1f (so %.1f chup %.1f)" % (m(r, 1, ids), m(r, 1, dg), m(r, 1, ph)),
        "| bang %.1f" % m(r, 2, ids),
        "| ct %.1f" % m(r, 3, ids),
        "| vs ViLite",
        ci(r, v0, 0),
    )
    if n not in ("ViLiteOCR", "PP-OCRv5", "du"):
        print(
            " " * 14,
            " vs du: tong",
            ci(r, du, 0),
            "chu",
            ci(r, du, 1),
            "bang",
            ci(r, du, 2),
            "| anh xoay chu",
            ci(r, du, 1, rot),
        )
D = {
    n: json.load(open(F + f"full/{n}.json", encoding="utf-8"))
    for n in V
    if n in NAMES and os.path.exists(F + f"full/{n}.json")
}
for n, o in D.items():
    print(
        n.ljust(14),
        "giay/trang TV %.2f" % np.median([v.get("s", np.nan) for v in o.values()]),
        "bang xuat",
        sum(v["md"].count("<table") for v in o.values()),
        "giong du",
        sum(o[k]["md"] == D[NAMES[0]][k]["md"] for k in o),
    )
print("bang dap an", sum(c["table"] for c in cat.values()))
