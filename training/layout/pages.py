# ruff: noqa: E741, E743
"""Tạo trang tài liệu tiếng Việt để dạy model chia vùng (23 lớp của PP-DocLayout-S/M).

page() dựng trang bằng HTML, COLLECT chạy trong trình duyệt để bỏ phần tràn trang và lấy khung thật của từng vùng,
degrade() giả lập ảnh chụp và tính lại khung theo đúng phép biến dạng. Không dùng ảnh hay bố cục của benchmark nào.
"""

import html
import math
import numpy as np
import cv2

CLASSES = [
    "paragraph_title",
    "image",
    "text",
    "number",
    "abstract",
    "content",
    "figure_title",
    "formula",
    "table",
    "table_title",
    "reference",
    "doc_title",
    "footnote",
    "header",
    "algorithm",
    "footer",
    "seal",
    "chart_title",
    "chart",
    "formula_number",
    "header_image",
    "footer_image",
    "aside_text",
]
FONTS = [
    "Liberation Serif",
    "Liberation Sans",
    "DejaVu Sans",
    "DejaVu Serif",
    "Noto Sans",
    "Noto Serif",
    "Open Sans",
    "Roboto",
    "Lato",
    "EB Garamond",
    "Times New Roman",
    "Arial",
]
E = html.escape


class Words:
    """Cắt cụm từ ngẫu nhiên từ các đoạn văn có sẵn."""

    def __init__(s, doan):
        s.d = doan

    def phrase(s, r, a, b):
        w = r.choice(s.d).split()
        n = r.randint(a, b)
        while len(w) < n:
            w += r.choice(s.d).split()
        i = r.randint(0, len(w) - n)
        t = " ".join(w[i : i + n]).strip(" ,.;:()")
        return t[:1].upper() + t[1:]

    def sentence(s, r, a=25, b=110):
        return s.phrase(r, a, b) + "."


def number(r):
    """Nội dung một ô số: tiền, phần trăm, ngày, số âm trong ngoặc."""
    k = r.random()
    if k < 0.45:
        return f"{r.randint(1, 10 ** r.randint(2, 11)):,}".replace(",", ".")
    if k < 0.6:
        return "%s,%s" % (r.randint(0, 99), r.randint(0, 99))
    if k < 0.7:
        return "(%s)" % f"{r.randint(100, 10**8):,}".replace(",", ".")
    if k < 0.8:
        return "%d%%" % r.randint(1, 100)
    if k < 0.88:
        return "-"
    if k < 0.94:
        return "V.%d" % r.randint(1, 30)
    return "%02d/%02d/%d" % (r.randint(1, 28), r.randint(1, 12), r.randint(1995, 2026))


def table(r, v, rong=False, ngan=False):
    """Bảng có kẻ, kẻ ngang, không kẻ, đầu bảng gộp ô. rong: nhiều cột, ngan: ít dòng."""
    c = r.randint(2, 8 if rong else 5)
    h = r.randint(2, 5) if ngan else int(min(34, 2 + r.expovariate(1 / 9)))
    kieu = r.choice(["du", "du", "du", "ngang", "ngang", "khong", "dau", "soc"])
    mau = r.choice(["#fff", "#eee", "#dbe7f5", "#f5e6d3", "#e2f0d9", "#1f3864", "#7f1d1d"])
    chu = "#fff" if mau in ("#1f3864", "#7f1d1d") else "#000"
    b = {
        "du": "td,th{border:%.1fpx solid #222}" % r.choice([0.7, 1, 1.6]),
        "ngang": "td,th{border-bottom:1px solid #777}",
        "khong": "",
        "dau": "th{border-top:2px solid #000;border-bottom:1.5px solid #000}tr:last-child td{border-bottom:2px solid #000}",
        "soc": "tr:nth-child(even) td{background:#eef2f7}",
    }[kieu]
    i = "b%d" % r.randint(0, 10**9)
    css = "".join("#%s %s" % (i, x) for x in b.replace("}td", "}\ntd").replace("}tr", "}\ntr").split("\n")).replace(
        "td,th{", "td,#%s th{" % i
    )
    pd = r.choice([1, 2, 4, 6, 9])
    al = r.choice(["left", "center"])
    loai = [r.choice(["so", "so", "chu", "dai"]) for _ in range(c)]
    loai[0] = r.choice(["chu", "chu", "stt", "dai"])

    def o(k, j):
        return (
            str(j + 1)
            if k == "stt"
            else number(r)
            if k == "so"
            else E(v.phrase(r, 1, 4))
            if k == "chu"
            else E(v.phrase(r, 4, 14))
        )

    t = "<tr>" + "".join("<th>%s</th>" % E(v.phrase(r, 1, 4)) for _ in range(c)) + "</tr>" if r.random() < 0.88 else ""
    if t and c > 3 and r.random() < 0.2:
        t = "<tr><th rowspan=2>%s</th><th colspan=%d>%s</th></tr><tr>%s</tr>" % (
            E(v.phrase(r, 1, 3)),
            c - 1,
            E(v.phrase(r, 2, 5)),
            "".join("<th>%s</th>" % E(v.phrase(r, 1, 2)) for _ in range(c - 1)),
        )
    for j in range(h):
        if r.random() < 0.05 and c > 2:
            t += "<tr><td colspan=%d style='font-weight:bold'>%s</td></tr>" % (c, E(v.phrase(r, 2, 7)))
            continue
        t += (
            "<tr>"
            + "".join(
                "<td style='text-align:%s'>%s</td>"
                % ("right" if k == "so" else al, "" if r.random() < 0.05 else o(k, j))
                for k in loai
            )
            + "</tr>"
        )
    w = r.choice(["100%", "100%", "100%", "auto", "%d%%" % r.randint(55, 95)])
    return f"<style>{css}#{i} th{{background:{mau};color:{chu}}}#{i} td,#{i} th{{padding:{pd}px {pd + 3}px}}</style><table id={i} data-l=table style='width:{w};margin:6px auto;border-collapse:collapse;font-size:{r.choice([0.75, 0.85, 0.95, 1])}em'>{t}</table>"


def picture(r, w=None, h=None):
    """Hình ngẫu nhiên bằng SVG, thay cho ảnh thật."""
    w = w or r.randint(160, 520)
    h = h or int(w * r.uniform(0.45, 1.1))

    def g():
        return "hsl(%d,%d%%,%d%%)" % (r.randint(0, 359), r.randint(0, 80), r.randint(15, 90))

    k = r.random()
    s = "<rect width=100% height=100% fill='{}'/>".format(g())
    if k < 0.65:
        s += (
            "<defs><linearGradient id=a><stop offset=0 stop-color='%s'/><stop offset=1 stop-color='%s'/></linearGradient><filter id=n><feTurbulence type='fractalNoise' baseFrequency='%.3f' numOctaves=4 seed=%d /><feColorMatrix type='saturate' values='%.1f'/></filter></defs><rect width=100%% height=100%% fill='url(#a)'/><rect width=100%% height=100%% filter='url(#n)' opacity='%.2f'/>"
            % (g(), g(), r.uniform(0.003, 0.05), r.randint(0, 9999), r.uniform(0, 1.5), r.uniform(0.3, 0.9))
        )
    for _ in range(r.randint(2, 14)):
        x, y, z = r.uniform(0, w), r.uniform(0, h), r.uniform(8, w / 3)
        q = r.random()
        st = "fill='%s' stroke='%s' stroke-width='%d' opacity='%.2f'" % (
            g() if r.random() < 0.8 else "none",
            g(),
            r.randint(0, 4),
            r.uniform(0.5, 1),
        )
        s += (
            "<circle cx=%d cy=%d r=%d %s/>" % (x, y, z / 2, st)
            if q < 0.35
            else "<ellipse cx=%d cy=%d rx=%d ry=%d %s/>" % (x, y, z / 2, z / 4 + 4, st)
            if q < 0.55
            else "<polygon points='%s' %s/>"
            % (
                " ".join(
                    "%d,%d" % (x + z * r.uniform(-0.6, 0.6), y + z * r.uniform(-0.6, 0.6))
                    for _ in range(r.randint(3, 7))
                ),
                st,
            )
            if q < 0.8
            else "<path d='M%d %d Q%d %d %d %d T%d %d' %s/>"
            % (*[r.uniform(0, w if i % 2 == 0 else h) for i in range(8)], st)
        )
    return f"<svg data-l=image width={w} height={h} viewBox='0 0 {w} {h}' style='display:block;margin:6px auto;{r.choice(['', 'border:1px solid #333', 'border-radius:12px'])}'>{s}</svg>"


def chart(r, v, w=None):
    """Biểu đồ cột, đường hoặc tròn."""
    w = w or r.randint(240, 520)
    h = int(w * r.uniform(0.5, 0.85))
    n = r.randint(3, 9)
    m = r.randint(1, 3)
    C = ["#4472c4", "#ed7d31", "#a5a5a5", "#ffc000", "#70ad47", "#333", "#888"]
    r.shuffle(C)
    x0, y0 = w * 0.12, h * 0.84
    s = "<rect width=100% height=100% fill='#fff'/>"
    k = r.random()
    f = max(8, w * 0.027)
    if k < 0.2:
        a = 0
        for i in range(n):
            b = a + 2 * math.pi / n
            R = h * 0.36
            s += "<path d='M%d %d L%d %d A%d %d 0 0 1 %d %d Z' fill='%s' stroke='#fff'/>" % (
                w * 0.38,
                h / 2,
                w * 0.38 + R * math.cos(a),
                h / 2 + R * math.sin(a),
                R,
                R,
                w * 0.38 + R * math.cos(b),
                h / 2 + R * math.sin(b),
                C[i % 7],
            )
            a = b
            s += "<rect x=%d y=%d width=9 height=9 fill='%s'/><text x=%d y=%d font-size=%d>%s</text>" % (
                w * 0.72,
                h * 0.15 + i * f * 1.6,
                C[i % 7],
                w * 0.72 + 13,
                h * 0.15 + i * f * 1.6 + 9,
                f,
                E(v.phrase(r, 1, 2)[:14]),
            )
    else:
        for i in range(5):
            y = y0 - (y0 - h * 0.1) * i / 4
            s += "<line x1=%d x2=%d y1=%d y2=%d stroke='#ccc'/><text x=2 y=%d font-size=%d>%d</text>" % (
                x0,
                w * 0.97,
                y,
                y,
                y + 4,
                f,
                i * r.choice([5, 10, 25]),
            )
        for j in range(m):
            p = [(x0 + (w * 0.85) * (i + 0.5) / n, y0 - (y0 - h * 0.12) * r.random()) for i in range(n)]
            if k < 0.65:
                s += "".join(
                    "<rect x=%d y=%d width=%d height=%d fill='%s'/>"
                    % (a - w * 0.3 / n + j * w * 0.6 / n / m, b, w * 0.55 / n / m, y0 - b, C[j])
                    for a, b in p
                )
            else:
                s += "<polyline points='%s' fill='none' stroke='%s' stroke-width=2 />" % (
                    " ".join("%d,%d" % q for q in p),
                    C[j],
                ) + "".join("<circle cx=%d cy=%d r=3 fill='%s'/>" % (a, b, C[j]) for a, b in p)
        s += "".join(
            "<text x=%d y=%d font-size=%d text-anchor='middle'>%s</text>"
            % (
                x0 + (w * 0.85) * (i + 0.5) / n,
                y0 + f * 1.5,
                f,
                E(r.choice([str(2015 + i), v.phrase(r, 1, 1)[:8], "T%d" % (i + 1)])),
            )
            for i in range(n)
        ) + "<path d='M%d %d V%d H%d' fill='none' stroke='#000'/>" % (x0, h * 0.08, y0, w * 0.97)
    return f"<svg data-l=chart width={w} height={h} style='display:block;margin:6px auto'>{s}</svg>"


def formula(r):
    """Công thức MathML, có thể kèm số thứ tự."""

    def x():
        return "<mi>%s</mi>" % r.choice("xyzabcntkmαβθλ")

    def n():
        return "<mn>%d</mn>" % r.randint(1, 99)

    def a():
        return r.choice([x, n])()

    def o():
        return "<mo>%s</mo>" % r.choice(["+", "−", "=", "≤", "⋅", "⇔", "⇒"])

    def g(d=0):
        k = r.random()
        if d > 1 or k < 0.25:
            return a()
        if k < 0.45:
            return "<mfrac><mrow>%s%s%s</mrow><mrow>%s</mrow></mfrac>" % (g(d + 1), o(), a(), g(d + 1))
        if k < 0.6:
            return "<msup>%s%s</msup>" % (x(), a())
        if k < 0.7:
            return "<msqrt>%s%s%s</msqrt>" % (a(), o(), a())
        if k < 0.8:
            return "<munderover><mo>∑</mo><mrow>%s<mo>=</mo><mn>1</mn></mrow>%s</munderover>%s" % (x(), x(), a())
        if k < 0.88:
            return "<mi>%s</mi><mo>(</mo>%s<mo>)</mo>" % (r.choice(["sin", "cos", "log", "f"]), x())
        return "<msub>%s%s</msub>" % (x(), a())

    def e():
        return "".join(g() + o() for _ in range(r.randint(1, 5))) + g()

    if r.random() < 0.15:
        b = "<mrow><mo>{</mo><mtable>%s</mtable></mrow>" % "".join(
            "<mtr><mtd>%s</mtd></mtr>" % e() for _ in range(r.randint(2, 3))
        )
    else:
        b = e()
    f = "<math display=block data-l=formula style='display:inline-block;font-size:%.2fem'><mrow>%s</mrow></math>" % (
        r.uniform(1, 1.4),
        b,
    )
    s = (
        "<span data-l=formula_number style='float:right'>(%s)</span>"
        % r.choice([str(r.randint(1, 40)), "%d.%d" % (r.randint(1, 9), r.randint(1, 20))])
        if r.random() < 0.35
        else ""
    )
    return "<div style='text-align:%s;margin:8px 0'>%s%s</div>" % (r.choice(["center", "center", "left"]), s, f)


def stamp(r):
    """Con dấu đỏ đè lên trang."""
    z = r.randint(90, 150)
    return f"<svg data-l=seal width={z} height={z} viewBox='0 0 100 100' style='position:absolute;right:{r.randint(80, 260)}px;bottom:{r.randint(90, 260)}px;opacity:{r.uniform(0.6, 0.95):.2f}'><g fill='none' stroke='#d11' stroke-width=3><circle cx=50 cy=50 r=47 /><circle cx=50 cy=50 r=30 /></g><path id=q d='M50 50m-36 0a36 36 0 1 1 72 0' fill='none'/><text fill='#d11' font-size=10><textPath href='#q'>CỘNG HOÀ XÃ HỘI CHỦ NGHĨA</textPath></text><text x=50 y=60 fill='#d11' font-size=26 text-anchor=middle>★</text></svg>"


def page(r, v):
    """Trả về (html, rộng, cao, kiểu trang)."""
    kieu = r.choices(
        ["bao_cao", "hai_cot", "tap_chi", "de_thi", "slide", "tai_chinh", "sach", "ke_hinh"],
        [18, 16, 13, 13, 13, 14, 9, 4],
    )[0]
    W, H = (
        (1200, r.choice([675, 900]))
        if kieu == "slide"
        else (r.choice([1000, 1050]), r.choice([1414, 1414, 1300, 1480]))
    )
    f = r.choice(FONTS)
    fs = r.choice([13, 14, 15, 16, 17, 18, 20]) if kieu != "slide" else r.randint(19, 28)
    nen = r.choice(["#fff"] * 7 + ["#fdfaf2", "#f4f4f4"])
    lh = r.choice([1.15, 1.25, 1.4, 1.6])
    le = r.randint(35, 110)

    def H_(t, l, s=""):
        return f"<div data-l={l} style='{s}'>{t}</div>"

    def P(a=20, b=110):
        return H_(E(v.sentence(r, a, b)), "text", "text-align:%s;text-indent:%dpx;margin:%dpx 0" % (can, ti, mp))

    can = r.choice(["justify", "justify", "left"])
    ti = r.choice([0, 0, 25, 40])
    mp = r.choice([3, 6, 10])

    def td():
        return H_(
            E(
                (
                    "%s "
                    % r.choice(
                        [
                            "%d." % r.randint(1, 9),
                            "%d.%d." % (r.randint(1, 9), r.randint(1, 9)),
                            "I.",
                            "II.",
                            "Chương %d." % r.randint(1, 9),
                            "Điều %d." % r.randint(1, 60),
                            "Bài %d:" % r.randint(1, 40),
                            "a)",
                            "",
                        ]
                    )
                )
                + (v.phrase(r, 2, 11).upper() if r.random() < 0.25 else v.phrase(r, 2, 11))
            ),
            "paragraph_title",
            "font-weight:bold;font-size:%.2fem;color:%s;text-align:%s;margin:10px 0 4px"
            % (
                r.uniform(1, 1.45),
                r.choice(["#000"] * 4 + ["#1f3864", "#a11", "#0a6"]),
                r.choice(["left"] * 4 + ["center"]),
            ),
        )

    def cap(k):
        return H_(
            E(
                "%s %s%s %s"
                % (
                    {"table_title": "Bảng", "figure_title": "Hình", "chart_title": r.choice(["Hình", "Biểu đồ"])}[k],
                    r.randint(1, 30),
                    r.choice([".", ":", " –"]),
                    v.phrase(r, 3, 16),
                )
            ),
            k,
            "text-align:center;font-size:.9em;margin:4px 0;%s"
            % r.choice(["font-style:italic", "font-weight:bold", ""]),
        )

    def B(ngan=False):
        return (lambda c, t: "<div style='break-inside:avoid'>%s</div>" % (c + t if r.random() < 0.75 else t + c))(
            cap("table_title") if r.random() < 0.65 else "", table(r, v, cot == 1, ngan)
        )

    def I(w=None):
        return "<div style='break-inside:avoid'>%s%s</div>" % (
            picture(r, w),
            cap("figure_title") if r.random() < 0.6 else "",
        )

    def G(w=None):
        return "<div style='break-inside:avoid'>%s%s</div>" % (
            chart(r, v, w),
            cap("chart_title") if r.random() < 0.6 else "",
        )

    def ds():
        return "".join(
            H_(E(r.choice(["– ", "• ", "+ ", "%d. " % (i + 1)]) + v.phrase(r, 4, 26)), "text", "margin:3px 0 3px 18px")
            for i in range(r.randint(2, 6))
        )

    cot = {"hai_cot": 2, "tap_chi": r.choice([2, 3, 3, 4])}.get(kieu, 1)
    cw = (W - 2 * le - 24 * (cot - 1)) // cot

    def wi():
        return r.randint(int(cw * 0.45), int(cw * 0.98))

    def wi1():
        return min(560, wi())

    dau_ = (
        H_(E(v.phrase(r, 3, 9)), "header", "position:absolute;top:18px;left:%dpx;font-size:.75em" % le)
        if r.random() < 0.4 and kieu != "slide"
        else ""
    )
    dau_ += (
        H_(E(v.phrase(r, 2, 6)), "header", "position:absolute;top:18px;right:%dpx;font-size:.75em" % le)
        if dau_ and r.random() < 0.4
        else ""
    )
    dau_ += (
        H_(E(v.phrase(r, 4, 14)), "footer", "position:absolute;bottom:16px;left:%dpx;font-size:.75em" % le)
        if r.random() < 0.3
        else ""
    )
    dau_ += (
        "<div style='position:absolute;bottom:16px;width:100%%;left:0;text-align:%s;padding:0 %dpx;box-sizing:border-box'><span data-l=number>%s</span></div>"
        % (r.choice(["center", "right"]), le, r.randint(1, 400))
        if r.random() < 0.55
        else ""
    )

    def tua(s=1):
        return H_(
            E(v.phrase(r, 3, 14).upper() if r.random() < 0.5 else v.phrase(r, 3, 14)),
            "doc_title",
            "text-align:%s;font-weight:bold;font-size:%.2fem;margin:14px 0;color:%s"
            % (
                r.choice(["center", "center", "left"]),
                r.uniform(1.4, 2.4) * s,
                r.choice(["#000"] * 3 + ["#1f3864", "#b00"]),
            ),
        )

    X = []
    top = ""
    if kieu == "bao_cao":
        if r.random() < 0.35:
            top += (
                "<table style='width:100%%;text-align:center;font-size:.95em'><tr><td>%s</td><td>%s</td></tr></table>"
                % (
                    H_(E(v.phrase(r, 3, 6).upper()), "text"),
                    H_("CỘNG HOÀ XÃ HỘI CHỦ NGHĨA VIỆT NAM<br><b>Độc lập – Tự do – Hạnh phúc</b>", "text"),
                )
            )
        if r.random() < 0.5:
            top += tua()
        for _ in range(16):
            X.append(r.choices([P, td, ds, B, I, G, lambda: formula(r)], [9, 4, 3, 2.5, 1.2, 1.2, 0.8])[0]())
        if r.random() < 0.15:
            top += stamp(r)
    elif kieu == "hai_cot":
        if r.random() < 0.45:
            top += tua(0.9) + H_(E("Tóm tắt: " + v.sentence(r, 50, 130)), "abstract", "font-size:.92em;margin:8px 40px")
        for _ in range(32):
            X.append(
                r.choices(
                    [P, td, lambda: B(r.random() < 0.6), lambda: I(wi()), lambda: G(wi()), lambda: formula(r)],
                    [10, 3, 1.8, 1.3, 1.3, 1.3],
                )[0]()
            )
        if r.random() < 0.2:
            X = (
                X[: r.randint(5, 9)]
                + [H_(E("TÀI LIỆU THAM KHẢO"), "paragraph_title", "font-weight:bold")]
                + [
                    H_(
                        "".join(
                            "<p style='margin:3px 0'>[%d] %s</p>" % (i + 1, E(v.phrase(r, 12, 30)))
                            for i in range(r.randint(6, 22))
                        ),
                        "reference",
                        "font-size:.9em",
                    )
                ]
            )
    elif kieu == "tap_chi":
        if r.random() < 0.6:
            top += tua(1.4)
        if r.random() < 0.4:
            top += picture(r, W - 2 * le, r.randint(180, 420))
        for _ in range(34):
            X.append(r.choices([P, td, lambda: I(wi()), lambda: B(True), ds], [11, 2.5, 3, 0.8, 0.8])[0]())
    elif kieu == "de_thi":
        if r.random() < 0.6:
            top += (
                "<table data-l=table style='width:100%%;border-collapse:collapse'><tr><td style='border:1px solid #000;padding:8px;text-align:center'>%s<br>Họ và tên: ...................<br>Lớp: ........</td><td style='border:1px solid #000;padding:8px;text-align:center'><b>%s</b><br>Thời gian làm bài: %d phút</td></tr></table>"
                % (E(v.phrase(r, 3, 6).upper()), E(v.phrase(r, 3, 8).upper()), r.choice([15, 45, 60, 90]))
                if r.random() < 0.6
                else tua(0.8)
            )
        for i in range(22):
            X.append(H_("<b>Câu %d.</b> %s" % (i + 1, E(v.sentence(r, 6, 45))), "text", "margin:6px 0"))
            q = r.random()
            da = [v.phrase(r, 1, 7) if r.random() < 0.6 else number(r) for _ in range(4)]
            if q < 0.45:
                X.append(
                    "<div style='display:flex;break-inside:avoid'>%s</div>"
                    % "".join(
                        "<div style='width:25%%'><span data-l=text>%s. %s</span></div>" % (z, E(a[:22]))
                        for z, a in zip("ABCD", da)
                    )
                )
            elif q < 0.7:
                X.append("".join(H_("%s. %s" % (z, E(a)), "text", "margin:2px 0 2px 14px") for z, a in zip("ABCD", da)))
            elif q < 0.78:
                X.append(formula(r))
            elif q < 0.86:
                X.append(I(r.randint(180, 420)))
            elif q < 0.93:
                X.append(B(True))
    elif kieu == "tai_chinh":
        top += H_(E(v.phrase(r, 4, 8).upper()), "text", "font-weight:bold")
        top += tua(0.8) if r.random() < 0.7 else ""
        if r.random() < 0.5:
            X = [H_(E("Đơn vị tính: VND"), "text", "text-align:right;font-style:italic")]
        X += [B() for _ in range(r.randint(1, 3))] + [r.choice([P, B, td])() for _ in range(5)]
    elif kieu == "sach":
        if r.random() < 0.4:
            top += tua()
        for _ in range(16):
            X.append(
                r.choices(
                    [P, td, lambda: I(wi1()), ds, lambda: B(True), lambda: formula(r)], [9, 2, 2.5, 1.5, 1.5, 1.5]
                )[0]()
            )
        if r.random() < 0.35:
            dau_ += H_(
                "<sup>%d</sup> %s" % (r.randint(1, 30), E(v.phrase(r, 8, 30))),
                "footnote",
                "position:absolute;bottom:48px;left:%dpx;right:%dpx;font-size:.75em;background:%s;border-top:1px solid #777"
                % (le, le, nen),
            )
    elif kieu == "ke_hinh":
        n = r.choice([2, 3])
        w = (W - 2 * le - 20 * n) // n
        top += tua(0.7) + "<table data-l=table style='border-collapse:collapse;margin:auto'>%s</table>" % "".join(
            "<tr>%s</tr>"
            % "".join(
                "<td style='border:1px solid #000;padding:6px;text-align:center'>%s%s</td>"
                % (picture(r, w - 30, int(w * 0.55)).replace("data-l=image", ""), E(v.phrase(r, 1, 4)))
                for _ in range(n)
            )
            for _ in range(r.choice([2, 3]))
        )
        X = [r.choice([P, B, td])() for _ in range(6)]
    else:
        nen = r.choice(
            [
                "#fff",
                "#fff",
                "#fdf6e3",
                "#e8f0fb",
                "#16325c",
                "#223",
                "linear-gradient(120deg,#fff,#cfe0f5)",
                "linear-gradient(#0b3d66,#1277a8)",
            ]
        )
        toi = nen in ("#16325c", "#223") or "0b3d66" in nen
        mau = "#fff" if toi else "#111"
        top = H_(
            E(v.phrase(r, 3, 11).upper() if r.random() < 0.5 else v.phrase(r, 3, 11)),
            "doc_title" if r.random() < 0.5 else "paragraph_title",
            "font-weight:bold;font-size:%.2fem;text-align:%s;color:%s;margin-bottom:14px"
            % (r.uniform(1.3, 1.9), r.choice(["center", "left"]), r.choice([mau, "#ffd24a" if toi else "#b00"])),
        )

        def gd():
            return "".join(
                H_(
                    E(r.choice(["• ", "– ", "❖ ", "✓ ", "", ""]) + v.phrase(r, 3, 17)),
                    "text",
                    "margin:%dpx 0 0 %dpx" % (r.randint(5, 14), r.choice([0, 15, 35])),
                )
                for _ in range(r.randint(2, 6))
            )

        def vien(t):
            return (
                "<div style='border:2px solid %s;border-radius:%dpx;padding:10px;margin:6px 0'>%s</div>"
                % (r.choice(["#1f5fa8", "#c33", "#888"]), r.choice([0, 14]), t)
                if r.random() < 0.35
                else t
            )

        def cl(w):
            return r.choices(
                [
                    lambda: vien(gd()),
                    lambda: picture(r, int(w * 0.9), r.randint(180, H - 330)),
                    lambda: chart(r, v, int(w * 0.9)),
                    lambda: table(r, v, w > 700, True),
                    lambda: formula(r) + vien(gd()),
                ],
                [10, 4, 2, 2.5, 1.5],
            )[0]()

        X = [
            "<div style='display:flex;gap:24px'><div style='flex:1;min-width:0'>%s</div><div style='flex:1;min-width:0'>%s</div></div>"
            % (cl((W - 2 * le) // 2), cl((W - 2 * le) // 2))
            if r.random() < 0.6
            else cl(W - 2 * le)
        ]
        X += [vien(gd())] if r.random() < 0.3 else []
        dau_ += "<style>body{color:%s}table{color:#111;background:#fff}</style>" % mau
    vach = "column-rule:1px solid #999;" if r.random() < 0.2 else ""
    than = f"<div id=than style='flex:1;min-height:0;{'columns:%d;column-gap:24px;column-fill:auto;%s' % (cot, vach) if cot > 1 else ''}'>{''.join('<div class=k>%s</div>' % x for x in X)}</div>"
    return (
        f"<!doctype html><meta charset=utf-8><style>*{{box-sizing:border-box}}body{{margin:0;background:{nen}}}#p{{position:relative;width:{W}px;height:{H}px;padding:{r.randint(45, 90)}px {le}px {r.randint(60, 95)}px;background:{nen};font:{fs}px/{lh} '{f}','Liberation Serif',serif;display:flex;flex-direction:column;overflow:hidden}}p{{margin:0}}td{{vertical-align:middle}}</style><div id=p>{dau_}<div id=top>{top}</div>{than}</div>",
        W,
        H,
        kieu,
    )


COLLECT = """()=>{const p=document.getElementById('p').getBoundingClientRect(),t=document.getElementById('than');const b=t.getBoundingClientRect(),day=b.bottom+2;
for(const k of [...t.children]){const s=[...k.querySelectorAll('[data-l]')];let hong=false;for(const e of s){for(const q of e.getClientRects()){if(q.bottom>day||q.right>p.right-4)hong=true}}if(hong)k.remove()}
const O=[];for(const e of document.querySelectorAll('[data-l]')){const l=e.dataset.l;let R=[];if(['table','image','chart','seal'].includes(l)){const q=e.getBoundingClientRect();R=[[q.left,q.top,q.right,q.bottom]]}else{const g=document.createRange();g.selectNodeContents(e);let L=[...g.getClientRects()].filter(q=>q.width>1&&q.height>1);if(l==='formula'){const q=e.getBoundingClientRect();L=[q]}
let c=null;for(const q of L){if(c&&(q.top<c[1]-q.height*1.5||q.left>c[2]+60)){R.push(c);c=null}if(!c)c=[q.left,q.top,q.right,q.bottom];else c=[Math.min(c[0],q.left),Math.min(c[1],q.top),Math.max(c[2],q.right),Math.max(c[3],q.bottom)]}if(c)R.push(c)}
for(const q of R)if(q[2]-q[0]>4&&q[3]-q[1]>4&&q[0]<p.right&&q[1]<p.bottom)O.push([l,q])}return O}"""


def degrade(r, im, K, muc):
    """Giả lập ảnh chụp sau khi xoay và làm phẳng: còn cong, xéo, tối, mờ, mất mép. K: [nhãn, [x0, y0, x1, y1]]."""
    g = np.random.default_rng(r.randint(0, 2**31))
    h, w = im.shape[:2]
    if muc == 0:
        return im, K
    if r.random() < 0.75:  # thêm nền xung quanh hoặc cắt mép
        m = [r.uniform(-0.03, 0.10) for _ in range(4)]
        t, b, l, q = [int(z * (h if i < 2 else w)) for i, z in enumerate(m)]
        H, W2 = h + t + b, w + l + q
        nen = np.full((H, W2, 3), [r.randint(20, 215) for _ in range(3)], np.uint8)
        nen = np.clip(
            nen + cv2.resize(g.normal(0, r.uniform(4, 30), (12, 9, 3)), (W2, H), interpolation=cv2.INTER_CUBIC), 0, 255
        ).astype(np.uint8)
        y0, x0 = max(0, t), max(0, l)
        a = im[max(0, -t) : h - max(0, -b), max(0, -l) : w - max(0, -q)]
        nen[y0 : y0 + a.shape[0], x0 : x0 + a.shape[1]] = a
        im = nen
        K = [[n, [z[0] + l, z[1] + t, z[2] + l, z[3] + t]] for n, z in K]
        h, w = H, W2
    A = (0.004 + 0.012 * muc) * w * r.random()
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    f = [r.uniform(0.5, 2.2) for _ in range(4)]
    ph = [r.uniform(0, 6.3) for _ in range(4)]

    def dx(X, Y):
        return A * (np.sin(2 * np.pi * f[0] * Y / h + ph[0]) + 0.5 * np.sin(2 * np.pi * f[1] * X / w + ph[1]))

    def dy(X, Y):
        return A * (np.sin(2 * np.pi * f[2] * X / w + ph[2]) + 0.5 * np.sin(2 * np.pi * f[3] * Y / h + ph[3]))

    c = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    d = c + np.float32([[r.uniform(-1, 1) * 0.022 * muc * w for _ in range(2)] for _ in range(4)])
    M = cv2.getPerspectiveTransform(c, d)
    N = np.linalg.inv(M)
    Z = N[2, 0] * x + N[2, 1] * y + N[2, 2]
    sx, sy = (N[0, 0] * x + N[0, 1] * y + N[0, 2]) / Z, (N[1, 0] * x + N[1, 1] * y + N[1, 2]) / Z
    im = cv2.remap(
        im,
        (sx + dx(sx, sy)).astype(np.float32),
        (sy + dy(sx, sy)).astype(np.float32),
        cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=[r.randint(0, 230)] * 3,
    )
    O = []
    for n, (a, b, e, q) in K:
        u = np.linspace(0, 1, 9)
        X = np.r_[a + (e - a) * u, a + (e - a) * u, np.full(9, a), np.full(9, e)]
        Y = np.r_[np.full(9, b), np.full(9, q), b + (q - b) * u, b + (q - b) * u]
        P, Q = X.copy(), Y.copy()
        for _ in range(4):
            P, Q = X - dx(P, Q), Y - dy(P, Q)
        S = cv2.perspectiveTransform(np.stack([P, Q], 1)[None].astype(np.float64), M)[0]
        k = [max(0, S[:, 0].min()), max(0, S[:, 1].min()), min(w, S[:, 0].max()), min(h, S[:, 1].max())]
        if (k[2] - k[0]) * (k[3] - k[1]) > 0.35 * (e - a) * (q - b) and k[2] - k[0] > 4 and k[3] - k[1] > 4:
            O.append([n, [float(z) for z in k]])
    v = im.astype(np.float32)
    s = cv2.resize(
        g.uniform(1 - 0.55 * muc * r.random(), 1.05, (r.randint(2, 4), r.randint(2, 4))).astype(np.float32),
        (w, h),
        interpolation=cv2.INTER_CUBIC,
    )
    v *= (
        s[..., None]
        * np.float32([r.uniform(0.82, 1.03), r.uniform(0.92, 1.02), r.uniform(0.92, 1.05)])
        * r.uniform(0.45 if muc > 0.6 else 0.75, 1.05)
    )
    if r.random() < 0.25:
        cx, cy = r.uniform(0, w), r.uniform(0, h)
        v += np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * (r.uniform(0.08, 0.25) * w) ** 2))[..., None] * r.uniform(
            40, 130
        )
    if r.random() < 0.15:
        v += r.uniform(4, 14) * np.sin((x * r.uniform(-0.3, 0.3) + y) * r.uniform(0.8, 2.6))[..., None]
    if r.random() < 0.6 * muc + 0.2:
        v = cv2.GaussianBlur(v, (0, 0), r.uniform(0.4, 0.6 + 1.3 * muc))
    v = np.clip(v + g.normal(0, r.uniform(0, 9 * muc), v.shape), 0, 255).astype(np.uint8)
    return cv2.imdecode(cv2.imencode(".jpg", v, [1, r.randint(35, 92)])[1], 1), O
