"""Bảng điểm quy trình đầy đủ trên MDPBench hoặc SEA-Vision, đọc từ kết quả của bộ chấm MDPBench (CDM cho công thức).

python pipeline_table.py <trang.json> <mốc> <thư mục mdp>[:tên,tên] ...

trang.json: {tên trang: {"tai_lieu": ..., "nhom": ..., "dem": {loại vùng: số lượng}}}, làm từ đáp án của benchmark.
Điểm mỗi trang là trung bình các phần có trong trang (chữ, bảng, công thức). "Tổng" theo bộ chấm gốc, công thức bị khớp nhầm
vào chữ thì không tính; "tổng chặt" tính mọi công thức bị sót là 0. Khoảng tin cậy 95%: lấy mẫu lại theo tài liệu.

CDM vẽ công thức bằng LaTeX. Máy quá tải thì hết giờ và chấm 0 oan: chạy tối đa 3 tiến trình, giới hạn 300 giây mỗi công thức.
"""

import collections
import glob
import json
import os
import re
import sys

import numpy as np

COLUMNS = ("tổng", "tổng chặt", "chữ", "bảng", "công thức", "thứ tự")


def read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def page_scores(text=None, tables=(), formulas=(), n_tables=0, n_formulas=0, order=None):
    """Điểm một trang theo COLUMNS, thang 100. text, order là khoảng cách sửa đã chuẩn hoá; None là trang không có phần đó."""
    c = np.nan if text is None else 100 * max(0, 1 - text)
    t = 100 * np.mean(tables) if len(tables) else 0.0 if n_tables else np.nan
    loose = 100 * np.mean(formulas) if len(formulas) else np.nan
    strict = 100 * sum(formulas) / max(n_formulas, len(formulas)) if n_formulas else np.nan
    total = [[x for x in (c, t, f) if x == x] for f in (loose, strict)]
    order = np.nan if order is None else 100 * (1 - order)
    return [*(np.mean(x) if x else np.nan for x in total), c, t, strict, order]


def load(folder, name, pages):
    def result(part, default=None):
        path = f"{folder}/{name}_result_{part}.json"
        return read(path) if default is None or os.path.exists(path) else default

    text, order = result("text_block_All_per_page_edit"), result("reading_order_All_per_page_edit")
    tables, formulas = collections.defaultdict(list), collections.defaultdict(list)
    for key, v in result("table_All_per_table_TEDS", {}).items():
        tables[re.sub(r"_\[?[\d, ]+\]?$", "", key)].append(v["TEDS"])
    for key, v in result("display_formula_All_per_sample_CDM", {}).items():
        formulas[re.sub(r"_\[[^\]]*\]$|_\d+$", "", key)].append(v)
    rows = []
    for k, page in pages.items():
        n = page["dem"]
        counts = n.get("table", 0), n.get("equation_isolated", 0)
        rows.append(page_scores(text.get(k), tables[k], formulas[k], *counts, order.get(k)))
    return np.array(rows, float)


def mean(x, weight=None):
    """Trung bình bỏ ô trống; weight nhiều hàng thì mỗi hàng là một lần lấy mẫu lại."""
    weight = np.ones(len(x)) if weight is None else weight
    seen = ~np.isnan(x)
    return (np.where(seen, x, 0) * weight).sum(-1) / (weight * seen).sum(-1)


def resample(documents, times=2000):
    names = sorted(set(documents))
    member = np.array([[d == n for d in documents] for n in names], float)
    picks = np.random.default_rng(0).integers(0, len(names), (times, len(names)))
    return np.array([np.bincount(p, minlength=len(names)) @ member for p in picks])


def main(meta, base, *folders):
    pages = dict(sorted(read(meta).items()))
    runs = {}
    for arg in folders:
        folder, _, names = arg.rpartition(":") if re.search(r":[^/\\]*$", arg) else (arg, "", "")
        found = glob.glob(f"{folder}/*_result_text_block_result.json")
        for n in names.split(",") if names else sorted(os.path.basename(f).split("_result_text_")[0] for f in found):
            runs[n] = load(folder, n, pages)
    weight = resample([p["tai_lieu"] for p in pages.values()])
    print(len(pages), "trang |", " | ".join(COLUMNS))
    for n, x in runs.items():
        line = " ".join(f"{mean(c):6.1f}" for c in x.T)
        if n != base:
            for j in range(4):
                diff = mean(x[:, j]) - mean(runs[base][:, j])
                low, high = np.nanpercentile(mean(x[:, j], weight) - mean(runs[base][:, j], weight), [2.5, 97.5])
                line += f" | {COLUMNS[j]} {diff:+.1f} [{low:+.1f}, {high:+.1f}]"
        print(n.ljust(20), line)
    groups = [p["nhom"] for p in pages.values()]
    print("tổng chặt theo nhóm:", dict(collections.Counter(groups)))
    for n, x in runs.items():
        by = {g: mean(x[[h == g for h in groups], 1]) for g in sorted(set(groups))}
        print(n.ljust(20), " ".join(f"{g} {v:.1f}" for g, v in by.items()))


if __name__ == "__main__":
    main(*sys.argv[1:])
