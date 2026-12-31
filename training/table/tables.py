"""Tạo ảnh bảng tiếng Việt để dạy tiếp model dựng bảng SLANet_plus.

table() trả về HTML và lưới ô, COLLECT lấy khung từng ô và khung chữ trong ô từ trình duyệt, tokens() đổi lưới thành chuỗi nhãn
theo kiểu PubTabNet, photo() giả lập ảnh chụp rồi cắt sát bảng như bước chia vùng. Không dùng ảnh hay nội dung của benchmark nào.
"""

import html
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "layout"))
from pages import FONTS, degrade, number  # noqa: E402

E = html.escape
KINDS = ["data", "wide", "form", "finance", "schedule", "group"]
MAX_TOKENS = 480  # SLANet_plus đọc tối đa 500 ký hiệu mỗi bảng

COLLECT = """()=>{const t=document.getElementById('t'),q=t.getBoundingClientRect(),X=scrollX,Y=scrollY;
const box=r=>[r.left+X,r.top+Y,r.right+X,r.bottom+Y];
const cells=[...t.querySelectorAll('td,th')].map(e=>{const g=document.createRange();g.selectNodeContents(e);
const L=[...g.getClientRects()].filter(r=>r.width>1&&r.height>1);let c=null;
for(const r of L){const b=box(r);c=c?[Math.min(c[0],b[0]),Math.min(c[1],b[1]),Math.max(c[2],b[2]),Math.max(c[3],b[3])]:b}
return [box(e.getBoundingClientRect()),c]});return {table:box(q),cells}}"""


def cell(text="", rows=1, cols=1, head=False, style=""):
    return {"text": text, "rows": rows, "cols": cols, "head": head, "style": style}


def value(r, v, kind, j):
    """Chữ trong một ô theo loại cột."""
    if kind == "stt":
        return r.choice(["%d", "%d", "%d.", "%02d"]) % (j + 1)
    if kind == "num":
        return number(r)
    if kind == "code":
        return "%s%s%0*d" % (r.choice("ABCDHKMNST"), r.choice(["", "-", "."]), r.randint(2, 6), r.randint(1, 9999))
    if kind == "tick":
        return r.choice(["x", "X", "✓", "", "", "Có", "Không", "-"])
    if kind == "time":
        return "%d:%02d%s" % (
            r.randint(6, 21),
            r.choice([0, 0, 15, 30, 45]),
            r.choice(["", "", " - %d:00" % r.randint(8, 22)]),
        )
    if kind == "unit":
        return r.choice(["cái", "kg", "m²", "bộ", "giờ", "người", "%", "tấn", "hộp", "chiếc", "lần", "triệu đồng"])
    low, high = {"name": (1, 4), "phrase": (3, 9), "long": (8, 28)}[kind]
    return v.phrase(r, low, high)


def header(r, v, n):
    """Một hoặc hai hàng tiêu đề; hàng đầu có thể gộp cột, ô không gộp thì gộp hai hàng."""
    names = [v.phrase(r, 1, r.choice([2, 3, 5])) for _ in range(n)]
    if n < 4 or r.random() < 0.72:
        return [[cell(x, head=True) for x in names]]
    top, low, i = [], [], 0
    while i < n:
        k = r.randint(2, min(4, n - i)) if n - i >= 2 and r.random() < 0.5 else 1
        if k == 1:
            top.append(cell(names[i], rows=2, head=True))
        else:
            top.append(cell(v.phrase(r, 1, 4), cols=k, head=True))
            low += [cell(names[i + z], head=True) for z in range(k)]
        i += k
    return [top, low] if low else [[cell(x, head=True) for x in names]]


def grid(r, v, kind):
    """Danh sách hàng, mỗi hàng là danh sách ô thật sự được vẽ (ô bị gộp che thì không có)."""
    if kind == "form":
        n, h = r.choice([2, 2, 2, 4]), r.randint(2, 26)
        rows = (
            [[cell(v.phrase(r, 1, 3).capitalize(), head=r.random() < 0.7) for _ in range(n)]]
            if r.random() < 0.6
            else []
        )
        for _ in range(h):
            row = []
            for i in range(n // 2):
                name = v.phrase(r, 1, 6) + r.choice(["", ":", ""])
                fill = value(r, v, r.choice(["name", "num", "phrase", "phrase", "long", "code"]), 0)
                row += [
                    cell(name, style="font-weight:bold" if r.random() < 0.4 else ""),
                    cell("" if r.random() < 0.12 else fill),
                ]
            rows.append(row)
        return rows
    n = {
        "data": r.randint(2, 7),
        "wide": r.randint(7, 14),
        "finance": r.randint(3, 7),
        "schedule": r.randint(4, 8),
        "group": r.randint(3, 7),
    }[kind]
    h = min(36, 1 + int(r.expovariate(1 / 9))) if kind != "schedule" else r.randint(3, 10)
    pools = {
        "data": ["num", "num", "name", "name", "phrase", "long", "code", "unit", "time", "tick"],
        "wide": ["num", "num", "num", "tick", "code", "name", "unit"],
        "finance": ["num"],
        "schedule": ["name", "phrase"],
        "group": ["num", "name", "phrase", "unit"],
    }[kind]
    cols = [r.choice(pools) for _ in range(n)]
    cols[0] = r.choice(["stt", "name", "name", "phrase", "code"]) if kind != "schedule" else "time"
    if cols[0] == "stt" and n > 2:
        cols[1] = r.choice(["name", "phrase"])
    align = {k: r.choice(["left", "left", "center"]) for k in range(n)}
    empty = r.choice([0, 0.03, 0.03, 0.1, 0.35]) if kind != "schedule" else r.choice([0.1, 0.4])
    rows = header(r, v, n) if r.random() < 0.92 else []
    hold = 0  # số hàng còn bị ô gộp ở cột đầu che
    for j in range(h):
        if hold == 0 and n > 2 and r.random() < {"finance": 0.12, "group": 0.12}.get(kind, 0.025):
            rows.append(
                [cell(v.phrase(r, 2, 8), cols=n, style="font-weight:bold;text-align:%s" % r.choice(["left", "center"]))]
            )
            continue
        row = []
        for i, k in enumerate(cols):
            if i == 0 and hold:
                hold -= 1
                continue
            text = "" if i and r.random() < empty else value(r, v, k, j)
            side = "right" if k == "num" and r.random() < 0.8 else align[i]
            row.append(cell(text, style="text-align:" + side))
            if i == 0 and kind == "group" and h - j > 2 and r.random() < 0.5:
                row[0]["rows"] = r.randint(2, min(6, h - j))
                hold = row[0]["rows"] - 1
        if kind in ("finance", "group") and hold == 0 and n > 3 and r.random() < 0.06 and len(row) == n:
            row = [
                cell("Tổng cộng" if r.random() < 0.6 else v.phrase(r, 1, 3), cols=2, style="font-weight:bold"),
                *row[2:],
            ]
        rows.append(row)
    if hold:  # vòng lặp dừng khi ô gộp chưa hết: không xảy ra vì đã chặn theo h, giữ để báo lỗi sớm
        raise ValueError("ô gộp dài hơn bảng")
    return rows


def css(r):
    """Kiểu kẻ: đủ ô, kẻ ngang, kẻ dọc, chỉ viền ngoài, chỉ đầu bảng, tô xen kẽ, không kẻ."""
    line = "%.1fpx %s %s" % (
        r.choice([0.6, 1, 1, 1.5, 2]),
        r.choice(["solid"] * 6 + ["dotted"]),
        r.choice(["#000", "#222", "#666", "#aaa", "#ccc", "#4472c4"]),
    )
    kind = r.choice(["full"] * 6 + ["rows"] * 4 + ["cols", "outer", "head", "head", "zebra", "zebra", "none", "none"])
    out = {
        "full": f"#t td,#t th{{border:{line}}}",
        "rows": f"#t td,#t th{{border-bottom:{line}}}",
        "cols": f"#t td,#t th{{border-left:{line};border-right:{line}}}",
        "outer": f"#t{{border:{line}}}#t tr:first-child>*{{border-bottom:{line}}}",
        "head": f"#t tr:first-child>*{{border-top:{line};border-bottom:{line}}}#t tr:last-child>*{{border-bottom:{line}}}",
        "zebra": "#t tr:nth-child(even){background:%s}" % r.choice(["#f2f2f2", "#e9eff7", "#fdf1e6"]),
        "none": "",
    }[kind]
    fill = r.choice(["none"] * 5 + ["#eee", "#d9e2f3", "#e2efd9", "#fbe4d5", "#1f3864", "#4472c4", "#7f1d1d"])
    ink = "#fff" if fill in ("#1f3864", "#4472c4", "#7f1d1d") else "inherit"
    out += f"#t th{{background:{fill};color:{ink};font-weight:{r.choice(['bold', 'bold', 'bold', 'normal'])};text-align:{r.choice(['center', 'center', 'left'])}}}"
    y, x = r.choice([0, 1, 2, 3, 5, 8, 12]), r.choice([2, 4, 6, 8, 12, 18])
    return out + f"#t td,#t th{{padding:{y}px {x}px;vertical-align:{r.choice(['middle', 'middle', 'top'])}}}"


def table(r, v):
    """Bảng ngẫu nhiên: trả về (html, lưới ô, kiểu, rộng cửa sổ)."""
    kind = r.choices(KINDS, [30, 16, 20, 14, 8, 12])[0]
    rows = grid(r, v, kind)
    while len(tokens(rows)) > MAX_TOKENS:
        rows = grid(r, v, kind)
    page, width = draw(r, v, rows)
    return page, rows, kind, width


def draw(r, v, rows):
    """Vẽ lưới ô thành trang HTML với phông, cỡ chữ, kiểu kẻ ngẫu nhiên. Trả về (html, rộng cửa sổ)."""
    count = max(sum(c["cols"] for c in row) for row in rows)
    size = r.choice([11, 12, 13, 14, 15, 16, 18, 20])
    low = max(300, count * size * 4)
    width = r.randint(low, max(low + 1, 700, min(1500, count * size * 14)))
    body = "".join(
        "<tr>"
        + "".join(
            "<{0}{1}{2} style='{3}'>{4}</{0}>".format(
                "th" if c["head"] else "td",
                f" rowspan={c['rows']}" if c["rows"] > 1 else "",
                f" colspan={c['cols']}" if c["cols"] > 1 else "",
                c["style"],
                E(c["text"]),
            )
            for c in row
        )
        + "</tr>"
        for row in rows
    )
    paper = r.choice(["#fff"] * 7 + ["#fdfaf2", "#f4f4f4"])
    before, after = (E(v.sentence(r, 6, 40)) if r.random() < 0.5 else "" for _ in range(2))
    gap = r.randint(4, 26)
    page = (
        f"<style>body{{margin:46px;background:{paper};color:{r.choice(['#000', '#111', '#333'])};font:{size}px/{r.choice([1.1, 1.2, 1.35, 1.5])} "
        f"'{r.choice(FONTS)}'}}#t{{border-collapse:collapse;width:{r.choice(['auto', f'{width}px', f'{width}px', f'{width}px'])};max-width:{width}px}}"
        f"p{{margin:0;width:{width}px}}{css(r)}</style><p>{before}</p><table id=t style='margin:{gap}px 0'>{body}</table><p>{after}</p>"
    )
    return page, width + 92


def tokens(rows):
    """Chuỗi nhãn kiểu PubTabNet, ô không gộp là một cặp <td>, </td>."""
    out = []
    for row in rows:
        out.append("<tr>")
        for c in row:
            if c["rows"] == c["cols"] == 1:
                out += ["<td>", "</td>"]
            else:
                out.append("<td")
                out += [f' {k}="{n}"' for k, n in (("rowspan", c["rows"]), ("colspan", c["cols"])) if n > 1]
                out += [">", "</td>"]
        out.append("</tr>")
    return out


def photo(r, image, found):
    """Làm xấu ảnh rồi cắt quanh bảng. Trả về (ảnh, khung ô, khung chữ); khung mất vì ra ngoài ảnh là None."""
    boxes = [["table", found["table"]]]
    for i, (outer, text) in enumerate(found["cells"]):
        boxes.append([f"o{i}", outer])
        if text:
            boxes.append([f"c{i}", text])
    image, boxes = degrade(r, image, boxes, 0 if r.random() < 0.4 else r.uniform(0.05, 0.6))
    boxes = dict(boxes)
    if "table" not in boxes:
        return None
    x0, y0, x1, y1 = boxes["table"]
    w, h = x1 - x0, y1 - y0
    side = [r.uniform(-0.008, 0.03) if r.random() < 0.8 else r.uniform(0, 0.08) for _ in range(4)]
    a, b = max(0, int(x0 - min(side[0] * w, 40))), max(0, int(y0 - min(side[1] * h, 40)))
    c, d = (
        int(min(n, p + min(s * q, 40)))
        for n, p, s, q in ((image.shape[1], x1, side[2], w), (image.shape[0], y1, side[3], h))
    )
    if c - a < 40 or d - b < 20 or d - b > 3.2 * (c - a):  # bảng quá cao và hẹp hiếm gặp, thu nhỏ còn không đọc nổi
        return None

    def move(name):
        q = boxes.get(name)
        if q is None:
            return None
        q = [
            min(max(q[0] - a, 0), c - a),
            min(max(q[1] - b, 0), d - b),
            min(max(q[2] - a, 0), c - a),
            min(max(q[3] - b, 0), d - b),
        ]
        return [round(z, 1) for z in q] if q[2] - q[0] > 2 and q[3] - q[1] > 2 else None

    n = range(len(found["cells"]))
    return image[b:d, a:c], [move(f"o{i}") for i in n], [move(f"c{i}") for i in n]
