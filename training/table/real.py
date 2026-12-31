"""Đổi bảng thật có sẵn sang nhãn của SLANet_plus.

read_html(): bảng Wikipedia tiếng Việt trong VietnameseTableVQA (CC-BY-4.0) thành lưới ô, window(): cắt một đoạn hàng liền nhau
của bảng dài, read_voc(): khung hàng, cột, ô gộp của FinTabNet.c (CDLA-Permissive-2.0) thành chuỗi nhãn và khung từng ô.
"""

import json
import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

from tables import cell

VOID = {"br", "img", "hr", "input", "wbr", "link", "meta", "col", "source"}


class Reader(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows, self.now, self.stack, self.tables, self.hide = [], None, [], 0, 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in VOID:
            if tag == "br" and self.now:
                self.now["text"] += " "
            return
        hidden = (
            tag in ("style", "script", "caption")
            or "reference" in (a.get("class") or "")
            or "mw-editsection" in (a.get("class") or "")
            or "display:none" in (a.get("style") or "").replace(" ", "")
        )
        if tag == "table":
            self.tables += 1
        elif tag == "tr":
            self.rows.append([])
            self.now = None
        elif tag in ("td", "th") and self.rows:
            size = [int(m[0]) if (m := re.match(r"\s*\d+", a.get(k) or "")) else 1 for k in ("rowspan", "colspan")]
            self.now = cell("", *size, head=tag == "th")
            self.rows[-1].append(self.now)
        if self.stack and tag in ("td", "th", "tr"):  # thẻ trước có thể không đóng
            while self.stack and self.stack[-1][0] not in (
                "table",
                "tbody",
                "thead",
                "tfoot",
                "tr" if tag != "tr" else "table",
            ):
                self.hide -= self.stack.pop()[1]
        self.stack.append((tag, hidden))
        self.hide += hidden

    def handle_endtag(self, tag):
        if tag not in [t for t, _ in self.stack]:
            return
        while True:
            t, hidden = self.stack.pop()
            self.hide -= hidden
            if t == tag:
                break
        if tag in ("td", "th", "tr"):
            self.now = None

    def handle_data(self, data):
        if self.now is not None and not self.hide:
            self.now["text"] += data


def place(rows):
    """Vị trí (hàng, cột) của từng ô; None nếu các ô chồng nhau hoặc các hàng không đều."""
    taken, out = set(), []
    for i, row in enumerate(rows):
        j, line = 0, []
        for c in row:
            while (i, j) in taken:
                j += 1
            new = {(i + a, j + b) for a in range(c["rows"]) for b in range(c["cols"])}
            if new & taken:
                return None
            taken |= new
            line.append((i, j))
        out.append(line)
    if not taken or len(taken) != len(rows) * (1 + max(j for _, j in taken)) or max(i for i, _ in taken) >= len(rows):
        return None
    return out


def read_html(text, words=40):
    """Lưới ô của một bảng HTML; None nếu có bảng lồng nhau hoặc bảng không đều hàng cột."""
    if text.lstrip().startswith('"'):
        text = json.loads(text)
    p = Reader()
    p.feed(text)
    rows = [r for r in p.rows if r]
    if p.tables != 1 or len(rows) < 2 or len(rows) != len(p.rows):
        return None
    for i, row in enumerate(rows):
        for c in row:
            c["rows"] = min(c["rows"] or len(rows) - i, len(rows) - i)
            if not 1 <= c["cols"] <= 20 or c["rows"] > 20:
                return None
            c["text"] = " ".join(c["text"].split()[:words])
    if place(rows) is None or max(sum(c["cols"] for c in row) for row in rows) < 2:
        return None
    return rows


def window(r, rows, most):
    """Một đoạn hàng liền nhau tối đa most hàng, chỉ cắt ở chỗ không có ô gộp vắt qua."""
    cut = [0]
    for i, row in enumerate(rows):
        reach = max([i + 1, *(i + c["rows"] for c in row)])
        cut = [k for k in cut if k <= i or k >= reach]
        if i + 1 >= reach and all(a + c["rows"] <= i + 1 for a in range(i + 1) for c in rows[a]):
            cut.append(i + 1)
    pairs = [(a, b) for a in cut for b in cut if 2 <= b - a <= most]
    if not pairs:
        return None
    if r.random() < 0.5 and any(a == 0 for a, _ in pairs):  # một nửa số lần giữ phần đầu bảng
        pairs = [p for p in pairs if p[0] == 0]
    a, b = r.choice(pairs)
    return rows[a:b]


def read_voc(text):
    """Trả về (chuỗi nhãn, khung ô) từ XML của FinTabNet.c; None nếu ô gộp chồng nhau."""
    group = {}
    for o in ET.fromstring(text).iter("object"):
        b = o.find("bndbox")
        group.setdefault(o.findtext("name"), []).append(
            [float(b.findtext(k)) for k in ("xmin", "ymin", "xmax", "ymax")]
        )
    rows = sorted(group.get("table row", []), key=lambda b: b[1])
    cols = sorted(group.get("table column", []), key=lambda b: b[0])
    if len(rows) < 2 or len(cols) < 2:
        return None
    span = {}
    for x0, y0, x1, y1 in group.get("table spanning cell", []) + group.get("table projected row header", []):
        i = [k for k, b in enumerate(rows) if y0 <= (b[1] + b[3]) / 2 <= y1]
        j = [k for k, b in enumerate(cols) if x0 <= (b[0] + b[2]) / 2 <= x1]
        if not i or not j:
            return None
        if len(i) * len(j) == 1:
            continue
        for a in i:
            for b in j:
                if span.get((a, b), (i, j)) != (i, j):
                    return None
                span[a, b] = (i, j)
    grid, boxes = [], []
    for a in range(len(rows)):
        line = []
        for b in range(len(cols)):
            i, j = span.get((a, b), ([a], [b]))
            if (a, b) == (i[0], j[0]):
                line.append(cell("x", rows=len(i), cols=len(j)))
                boxes.append([cols[j[0]][0], rows[i[0]][1], cols[j[-1]][2], rows[i[-1]][3]])
        grid.append(line)
    return grid, boxes
