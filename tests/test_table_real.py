import json
import random
import sys
from pathlib import Path

import pytest

pytest.importorskip("cv2")
sys.path.insert(0, str(Path(__file__).parents[1] / "training" / "table"))
from real import place, read_html, read_voc, window  # noqa: E402
from tables import cell, tokens  # noqa: E402

HTML = """<table class="wikitable"><caption>Tên</caption><tbody><tr><th rowspan="2">Năm</th><th colspan="2">Giải
<sup class="reference">[1]</sup></th></tr><tr><th>A<br>B<th>C</tr><tr><td rowspan=9>2001</td><td></td>
<td><i><a href="/x">Hà &amp; Nội</a></i><span style="display: none">ẩn</span></td></tr><tr><td>1</td><td>2</td></tr></tbody></table>"""


def test_html_keeps_spans_and_visible_text():
    for text in (HTML, json.dumps(HTML)):
        rows = read_html(text)
        assert [[c["text"] for c in row] for row in rows] == [
            ["Năm", "Giải"],
            ["A B", "C"],
            ["2001", "", "Hà & Nội"],
            ["1", "2"],
        ]
        assert [rows[0][0]["rows"], rows[0][1]["cols"], rows[2][0]["rows"]] == [2, 2, 2]


def test_uneven_nested_or_tiny_tables_are_dropped():
    assert read_html("<table><tr><td>1<td>2</tr><tr><td>1</tr></table>") is None
    assert read_html("<table><tr><td>1<table><tr><td>2</table></tr><tr><td>1</tr></table>") is None
    assert read_html("<table><tr><td>1<td>2</tr></table>") is None


def test_window_never_cuts_a_merged_cell():
    rows = [[cell("h"), cell("h")]]
    for n in (2, 1, 3, 1, 1):
        rows += [[cell("a", rows=n), cell("b")], *([cell("b")] for _ in range(n - 1))]
    for seed in range(200):
        part = window(random.Random(seed), rows, 4)
        assert 2 <= len(part) <= 4 and place(part)


def voc(boxes):
    item = (
        "<object><name>{}</name><bndbox><xmin>{}</xmin><ymin>{}</ymin><xmax>{}</xmax><ymax>{}</ymax></bndbox></object>"
    )
    return "<annotation>" + "".join(item.format(*b) for b in boxes) + "</annotation>"


def test_voc_rows_columns_and_spans():
    base = [("table row", 0, y, 90, y + 10) for y in (10, 0, 20)] + [
        ("table column", x, 0, x + 30, 30) for x in (30, 0, 60)
    ]
    grid, boxes = read_voc(
        voc([*base, ("table spanning cell", 30, 0, 90, 10), ("table projected row header", 0, 20, 90, 30)])
    )
    assert [len(row) for row in grid] == [2, 3, 1]
    assert tokens(grid)[:7] == ["<tr>", "<td>", "</td>", "<td", ' colspan="2"', ">", "</td>"]
    assert boxes[1] == [30, 0, 90, 10] and boxes[-1] == [0, 20, 90, 30]
    assert (
        read_voc(voc([*base, ("table spanning cell", 30, 0, 90, 10), ("table spanning cell", 30, 0, 60, 20)])) is None
    )
