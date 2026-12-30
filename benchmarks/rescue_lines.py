"""Chèn lại những dòng đã đọc được nhưng bị bước chia vùng bỏ. Chỉ là luật, không dùng model.

chu: chữ từng dòng; khung: [x0, y0, x1, y1] từng dòng; boxes: [nhãn, điểm, khung] của model chia vùng;
vung: [nhãn, khung, nội dung] theo thứ tự đọc.
"""

import re

IMAGE = {"image", "chart", "figure"}


def plain(s):
    return re.sub(r"\W+", "", s or "").lower()


def center(b):
    return (b[0] + b[2]) / 2, (b[1] + b[3]) / 2


def inside(b, area):
    x, y = center(b)
    return area[0] <= x <= area[2] and area[1] <= y <= area[3]


def lost_lines(chu, khung, boxes, share=0.5, least=20):
    """Dòng nằm ngoài mọi vùng, hoặc chỉ nằm trong một vùng ảnh ôm từ `share` số chữ của trang trở lên."""
    total = sum(map(len, chu)) or 1
    where = [[i for i, z in enumerate(boxes) if inside(b, z[2])] for b in khung]
    only_image = [bool(w) and all(boxes[i][0] in IMAGE for i in w) for w in where]
    big = set()
    for i, z in enumerate(boxes):
        if z[0] in IMAGE:
            n = sum(len(t) for t, w, o in zip(chu, where, only_image) if o and i in w)
            if n >= least and n / total >= share:
                big.add(i)
    return [k for k, t in enumerate(chu) if t.strip() and (not where[k] or (only_image[k] and big & set(where[k])))]


def rows(idx, khung):
    """Gom các khung cùng hàng, mỗi hàng xếp từ trái sang phải."""
    out = []
    for k in sorted(idx, key=lambda k: center(khung[k])[1]):
        y, h = center(khung[k])[1], khung[k][3] - khung[k][1]
        if out and abs(y - out[-1]["y"]) < 0.5 * min(h, out[-1]["h"]):
            r = out[-1]
            r["k"].append(k)
            r["y"] += (y - r["y"]) / len(r["k"])
        else:
            out.append({"y": y, "h": h, "k": [k]})
    for r in out:
        r["k"].sort(key=lambda k: khung[k][0])
        b = [khung[k] for k in r["k"]]
        r["b"] = [min(z[0] for z in b), min(z[1] for z in b), max(z[2] for z in b), max(z[3] for z in b)]
    return out


def paragraphs(idx, khung):
    out = []
    for r in rows(idx, khung):
        b, h = r["b"], r["h"]
        for p in reversed(out):
            q = p["b"]
            overlap = min(b[2], q[2]) - max(b[0], q[0])
            if 0 <= b[1] - q[3] + 0.6 * h < 1.6 * h and overlap > 0.3 * min(b[2] - b[0], q[2] - q[0]):
                p["rows"].append(r)
                p["b"] = [min(q[0], b[0]), q[1], max(q[2], b[2]), b[3]]
                break
        else:
            out.append({"rows": [r], "b": list(b)})
    return out


def block_positions(md, vung):
    """Chỗ kết thúc của từng vùng trong Markdown; vùng không dò ra thì bỏ qua."""
    out, at = [], 0
    for label, b, content in vung:
        if label in IMAGE or label == "table":
            j = min([x for x in (md.find(s, at) for s in ("![", "<table", "<div")) if x >= 0], default=-1)
        else:
            key = (content or "").strip()[:18]
            j = md.find(key, at) if len(key) >= 4 else -1
        if j < 0:
            continue
        end = md.find("\n\n", j)
        end = len(md) if end < 0 else end
        close = md.find("</table>", j) if label == "table" else -1
        if close >= 0:
            line = md.find("\n", close)
            end = max(end, line if line >= 0 else len(md))
        at = end
        out.append((b, end))
    return out


def rescue(md, chu, khung, boxes, vung, share=0.5):
    """Trả về Markdown mới và số dòng đã chèn. Mỗi đoạn được đặt sau vùng gần nhất ở phía trên nó."""
    seen = plain(md)
    idx = [k for k in lost_lines(chu, khung, boxes, share) if len(plain(chu[k])) < 4 or plain(chu[k]) not in seen]
    if not idx:
        return md, 0
    where = block_positions(md, vung)
    new = []
    for p in paragraphs(idx, khung):
        b = p["b"]
        above = [(q, e) for q, e in where if center(q)[1] <= center(b)[1] and min(b[2], q[2]) > max(b[0], q[0])]
        text = "\n".join(" ".join(chu[k].strip() for k in r["k"]) for r in p["rows"])
        new.append((max(above, key=lambda z: z[0][3])[1] if above else 0, b[1], text))
    out, last = [], 0
    for end, _, text in sorted(new):
        out += [md[last:end], "\n\n" + text + "\n\n"]
        last = end
    return re.sub(r"\n{3,}", "\n\n", "".join(out) + md[last:]).strip(), len(idx)
