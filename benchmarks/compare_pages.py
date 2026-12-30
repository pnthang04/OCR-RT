# ruff: noqa: E402, E731, E741
"""So mọi hệ thống với ViLiteOCR: F1 theo từ trên ảnh nguyên tấm, CER trên dòng hoá đơn; khoảng 95% lấy mẫu lại theo tài liệu."""

import collections
import glob
import html
import json
import os
import re
import sys
import numpy as np
from rapidfuzz.distance import Levenshtein as Lv

sys.path.insert(0, "benchmarks")
from metrics import norm

D = "data/phase6/"
J = lambda p: json.load(open(D + p, encoding="utf-8"))
nfc = lambda s: norm(s.replace("\u00d0", "Đ").replace("\u00f0", "đ"))
GT = J("base10a/gt.json")
KEEP = ("text_block", "title", "header", "footer", "figure_caption", "table_caption", "page_number", "reference")
for g in J("bench6b/md_vi.json"):
    GT["md_" + os.path.splitext(os.path.basename(g["page_info"]["image_path"]))[0]]["text"] = " ".join(
        re.sub(r"<[^>]+>", " ", html.unescape(d.get("html") or ""))
        if d["category_type"] == "table"
        else (d.get("text") or "")
        for d in g["layout_dets"]
        if d["category_type"] in KEEP + ("table",)
    )
S = collections.defaultdict(dict)
own = {
    "ViLiteOCR": ("v6tiny", "moi"),
    "ViLiteOCR 0.2": ("v6tiny", "demo_cu"),
    "PP-OCRv6 tiny (gốc)": ("v6tiny", "goc"),
    "PP-OCRv5 mobile": ("v5", "v5"),
}


def own_add(p, name):
    for n, (d, r) in own.items():
        S[n][name] = " ".join(b["texts"][r] for b in p["found"][d]["boxes"])


for k in range(4):
    for p in J(f"bench6b/bench.{k}.json"):
        own_add(p, p["name"])
    for p in J(f"bao_xua/bench.{k}.json"):
        own_add(p, "news_" + p["name"])
for k, p in J("vintext9/vintext_doc.json").items():
    own_add(p, "vt_" + k)
names = {
    "vietocr_transformer": "VietOCR Transformer",
    "vietocr_seq2seq": "VietOCR Seq2Seq",
    "easyocr": "EasyOCR",
    "tesseract_psm3": "Tesseract 5",
    "tesseract_psm11": "Tesseract 5 (chữ rời)",
    "ppocrv6_medium": "PP-OCRv6 medium",
    "paddleocr_vl_18": "PaddleOCR-VL 1.8",
    "qwen3_vl_4b": "Qwen3-VL 4B",
    "viesvtr": "VieSVTR v7",
    "medium_vi": "PP-OCRv6 medium tiếng Việt",
    "senocr_vi": "SenOCR-Vi",
    "senocr_vllm": "SenOCR-Vi",
    "senocr_vi.0": "SenOCR-Vi",
    "senocr_vi.1": "SenOCR-Vi",
    "senocr_vi.2": "SenOCR-Vi",
}
name = lambda f: names.get(f, "AsterNet" if f.startswith("aster") else f)
clean = lambda s: re.sub(r"<[^>]+>|```\w*|\$+|(?m:^#+ )|\*\*|\|", " ", s)
for f in glob.glob(D + "*/*.pages.json"):
    if "vlm11s" in f:
        continue
    o = json.load(open(f, encoding="utf-8"))
    b = os.path.basename(f)[:-11]
    S[name(b)].update(o["text"] if "text" in o else {k: clean(v["md"]) for k, v in o.items()})


def f1(a, b):
    a, b = [collections.Counter(nfc(x).lower().split()) for x in (a, b)]
    r = sum((a & b).values())
    return 200 * r / max(1, sum(a.values()) + sum(b.values()))


part = {
    "Tài liệu (MDPBench)": lambda s: s == "mdp",
    "Ảnh đời thường (CC-OCR)": lambda s: s == "cc",
    "Báo xưa": lambda s: s == "bao",
    "Biển hiệu (VinText test)": lambda s: s in ("vintext:test_image", "vintext:unseen_test_images"),
}
res = collections.defaultdict(dict)
rng = np.random.default_rng(0)
F = {n: {k: f1(GT[k]["text"], v) for k, v in t.items() if k in GT} for n, t in S.items()}
for title, ok in part.items():
    ks = [k for k in GT if ok(GT[k]["set"])]
    grp = collections.defaultdict(list)
    for n in F:
        c = [k for k in ks if k in F[n]]
        if not c:
            continue
        g = collections.defaultdict(list)
        for k in c:
            g[re.match(r"md_vi_[a-z]+_\d+", k)[0] if k.startswith("md_") else k].append(k)
        a = np.array([[sum(F[n][k] for k in v), sum(F["ViLiteOCR"][k] for k in v), len(v)] for v in g.values()])
        i = np.random.default_rng(0).integers(0, len(a), (2000, len(a)))
        s = a[i].sum(1)
        d = (s[:, 0] - s[:, 1]) / s[:, 2]
        res[title][n] = dict(
            n=len(c),
            diem=a[:, 0].sum() / a[:, 2].sum(),
            chenh=(a[:, 0] - a[:, 1]).sum() / a[:, 2].sum(),
            kh=[float(x) for x in np.percentile(d, [2.5, 97.5])],
        )
L = J("base10a/gt_lines.json")
O = {}
for f in glob.glob(D + "*/*.lines.json"):
    O[os.path.basename(f)[:-11]] = json.load(open(f, encoding="utf-8"))

if len(sys.argv) > 1:
    json.dump({k: v for k, v in res.items()}, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False)
for t, r in res.items():
    print("\n##", t)
    for n, v in sorted(r.items(), key=lambda x: -x[1]["diem"]):
        print(
            f"{n:32} n={v['n']:4} F1 {v['diem']:5.1f}  so voi ViLite {v['chenh']:+5.1f} [{v['kh'][0]:+.1f}, {v['kh'][1]:+.1f}]"
        )
ks = [k for k in L if nfc(L[k])]
for n, o in O.items():
    e = [Lv.distance(nfc(L[k]), nfc(o.get(k, ""))) for k in ks]
    print("hoa don", n, "%.2f" % (100 * sum(e) / sum(len(nfc(L[k])) for k in ks)))
