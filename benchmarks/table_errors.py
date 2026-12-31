"""Bảng hỏng ở đâu: python table_errors.py <dap_an.json> <full/tên.json> ...

dap_an.json: {tên trang: Markdown}. full/tên.json và chi_tiet/tên.json do pipeline_run.py ghi ra. Mỗi bảng Markdown trong đáp án
được ghép với bảng HTML giống chữ nhất mà máy dựng, rồi xếp vào một loại: sót, sai số cột, sai số hàng, hay đúng khung.
Markdown không ghi ô gộp nên chỉ dùng cho bộ ảnh có bảng đơn giản, ví dụ Viet-Table-Markdown.
"""

import collections
import json
import os
import re
import sys
import unicodedata
from html.parser import HTMLParser

from rapidfuzz.distance import Levenshtein


def clean(text):
    text = re.sub(r"<[^>]+>|\*\*|__|`|\\(?=\W)", " ", text)
    return " ".join(unicodedata.normalize("NFC", text).split())


def plain(text):
    """Bỏ dấu, bỏ khoảng trắng, chữ thường."""
    text = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return "".join(c for c in text if not unicodedata.combining(c) and not c.isspace())


def words(text):
    return collections.Counter(re.findall(r"\w+", text.lower()))


def markdown_tables(text):
    """Các bảng Markdown nằm ngoài khối mã, mỗi bảng là danh sách hàng, mỗi hàng là danh sách ô."""
    text = re.sub(r"```.*?(```|\Z)", "\n", text, flags=re.S)
    out = []
    for block in re.findall(r"(?:^[ \t]*\|.*(?:\n|\Z))+", text, re.M):
        rows = [re.split(r"(?<!\\)\|", re.sub(r"^\||\|$", "", line.strip())) for line in block.strip().split("\n")]
        rule = [i for i, r in enumerate(rows) if all(re.fullmatch(r"\s*:?-+:?\s*", c) for c in r)]
        if rule[:1] != [1] or len(rows) < 3:
            continue
        out.append([[clean(c) for c in r] for i, r in enumerate(rows) if i != 1])
    return out


class Tables(HTMLParser):
    """Đọc bảng HTML, ô gộp chỉ giữ chữ ở góc trên bên trái, các ô còn lại để trống."""

    def __init__(self):
        super().__init__()
        self.done, self.grid, self.cell = [], None, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "table":
            self.grid, self.row = {}, -1
        elif self.grid is None:
            return
        elif tag == "tr":
            self.row, self.col = self.row + 1, 0
        elif tag in ("td", "th"):
            self.row = max(self.row, 0)
            while (self.row, self.col) in self.grid:
                self.col += 1
            span = [int(a.get(k) or 1) if str(a.get(k) or 1).isdigit() else 1 for k in ("rowspan", "colspan")]
            for i in range(span[0]):
                for j in range(span[1]):
                    self.grid[self.row + i, self.col + j] = ""
            self.cell, self.col = (self.row, self.col), self.col + span[1]

    def handle_data(self, data):
        if self.cell:
            self.grid[self.cell] += data + " "

    def handle_endtag(self, tag):
        if tag in ("td", "th"):
            self.cell = None
        elif tag == "table" and self.grid is not None:
            if self.grid:
                h, w = (max(k[i] for k in self.grid) + 1 for i in (0, 1))
                self.done.append([[clean(self.grid.get((i, j), "")) for j in range(w)] for i in range(h)])
            self.grid = None


def html_tables(text):
    p = Tables()
    p.feed(text)
    return p.done


def similar(a, b):
    a, b = a.replace(" ", ""), b.replace(" ", "")
    return Levenshtein.normalized_similarity(a, b) if a or b else 1.0


def align(a, b, score):
    """Tổng điểm lớn nhất khi ghép hai dãy theo đúng thứ tự, chia cho dãy dài hơn."""
    best = [0.0] * (len(b) + 1)
    for x in a:
        new = [0.0]
        for j, y in enumerate(b):
            new.append(max(best[j + 1], new[j], best[j] + score(x, y)))
        best = new
    return best[-1] / max(len(a), len(b), 1)


def table_score(a, b):
    return align(a, b, lambda x, y: align(x, y, similar))


def overlap(a, b):
    a, b = (words(" ".join(c for r in t for c in r)) for t in (a, b))
    return 2 * sum((a & b).values()) / max(sum(a.values()) + sum(b.values()), 1)


def compare(truth, found, seen):
    """Một dòng kết quả cho mỗi bảng đáp án của một trang. seen là chữ mà bước đọc dòng thấy trên cả trang."""
    pairs = sorted(((overlap(t, f), i, j) for i, t in enumerate(truth) for j, f in enumerate(found)), reverse=True)
    match, used = {}, set()
    for s, i, j in pairs:
        if s >= 0.3 and i not in match and j not in used:
            match[i] = j
            used.add(j)
    out = []
    for i, t in enumerate(truth):
        need = words(plain_words(t))
        row = {"hang": len(t), "cot": len(t[0]), "doc": sum((need & seen).values()) / max(sum(need.values()), 1)}
        f = found[match[i]] if i in match else None
        if f is None:
            row |= {"loai": "sót", "diem": 0.0}
        else:
            kind = "sai cột" if len(f[0]) != len(t[0]) else "sai hàng" if len(f) != len(t) else "đúng khung"
            row |= {"loai": kind, "diem": table_score(t, f), "hang_doan": len(f), "cot_doan": len(f[0])}
        if row["loai"] == "đúng khung":
            cells = collections.Counter()
            for x, y in ((x.replace(" ", ""), y.replace(" ", "")) for r, q in zip(t, f) for x, y in zip(r, q)):
                same = (
                    "đúng"
                    if x == y
                    else "trống"
                    if not y
                    else "chỉ sai dấu, hoa thường"
                    if plain(x) == plain(y)
                    else "sai"
                )
                cells[same] += 1
            row["o"] = cells
        out.append(row)
    return out


def plain_words(table):
    return " ".join(" ".join(plain(w) for w in c.split()) for r in table for c in r)


def report(name, rows, extra):
    n = len(rows)
    kinds = collections.Counter(r["loai"] for r in rows)
    print(f"\n{name}: {n} bảng, điểm {100 * sum(r['diem'] for r in rows) / n:.1f}, bảng máy dựng thừa {extra}")
    for k in ("sót", "sai cột", "sai hàng", "đúng khung"):
        x = [r["diem"] for r in rows if r["loai"] == k]
        lost = 100 * sum(1 - s for s in x) / n
        print(
            f"  {k:11} {100 * kinds[k] / n:5.1f}% | điểm {100 * sum(x) / max(len(x), 1):5.1f} | làm mất {lost:4.1f} điểm"
        )
    cells = sum((r["o"] for r in rows if "o" in r), collections.Counter())
    print(
        "  ô trong bảng đúng khung:",
        {k: f"{100 * v / max(sum(cells.values()), 1):.1f}%" for k, v in cells.most_common()},
    )
    wrong = collections.Counter((r["cot_doan"] - r["cot"]) for r in rows if r["loai"] == "sai cột")
    print("  lệch số cột:", wrong.most_common(6))
    for label, key in (("theo số cột", "cot"), ("theo số hàng", "hang")):
        group = collections.defaultdict(list)
        for r in rows:
            group[min(r[key] // (2 if key == "cot" else 5), 4)].append(r["diem"])
        step = 2 if key == "cot" else 5
        print(
            f"  {label}:", {f"{g * step}+": f"{100 * sum(v) / len(v):.0f} ({len(v)})" for g, v in sorted(group.items())}
        )


def main(truth_path, *results):
    truth = {k: markdown_tables(v) for k, v in json.load(open(truth_path, encoding="utf-8")).items()}
    for path in results:
        name = os.path.splitext(os.path.basename(path))[0]
        pages = json.load(open(path, encoding="utf-8"))
        lines = json.load(open(f"{os.path.dirname(path)}/../chi_tiet/{name}.json", encoding="utf-8"))
        rows, extra = [], 0
        for k, tables in truth.items():
            found = html_tables(pages[k]["md"])
            seen = words(" ".join(plain(w) for s in lines[k].get("chu", []) for w in s.split()))
            got = compare(tables, found, seen)
            rows += got
            extra += len(found) - sum(r["loai"] != "sót" for r in got)
        gone = sum(r["doc"] < 0.5 for r in rows)
        print(f"\n{gone}/{len(rows)} bảng bị loại vì quá nửa số chữ không thấy trên ảnh")
        report(name, [r for r in rows if r["doc"] >= 0.5], extra)


if __name__ == "__main__":
    main(*sys.argv[1:])
