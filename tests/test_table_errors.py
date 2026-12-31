import sys
from pathlib import Path

import pytest

pytest.importorskip("rapidfuzz")
sys.path.insert(0, str(Path(__file__).parents[1] / "benchmarks"))
from table_errors import compare, html_tables, markdown_tables, table_score, words  # noqa: E402

TEXT = "# A\n\n| **Tên** | Số |\n|---|:-:|\n| Đỗ Hà | 12 |\n| Lê | 3 |\n\n```\n| a | b |\n|---|---|\n| 1 | 2 |\n```\n"
GRID = [["Tên", "Số"], ["Đỗ Hà", "12"], ["Lê", "3"]]
SEEN = words("ten so do ha 12 le 3")


def html(rows):
    return "<table>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"


def test_reads_tables_and_skips_code_blocks():
    assert markdown_tables(TEXT) == [GRID]
    assert html_tables("x" + html(GRID)) == [GRID]
    merged = "<table><tr><td colspan=2>A</td></tr><tr><td>b</td><td>c</td></tr></table>"
    assert html_tables(merged) == [[["A", ""], ["b", "c"]]]


def test_sorts_errors_by_kind():
    def kind(rows):
        return compare([GRID], html_tables(html(rows)) if rows else [], SEEN)[0]

    assert kind(None)["loai"] == "sót"
    assert kind([r + [""] for r in GRID])["loai"] == "sai cột"
    assert kind(GRID[:2])["loai"] == "sai hàng"
    good = kind([["Tên", "Số"], ["Đô Hà", "12"], ["Lê", ""]])
    assert good["loai"] == "đúng khung" and good["doc"] == 1
    assert good["o"] == {"đúng": 4, "chỉ sai dấu, hoa thường": 1, "trống": 1}


def test_score_is_one_only_for_the_same_table():
    assert table_score(GRID, GRID) == pytest.approx(1)
    assert table_score(GRID, GRID[:2]) == pytest.approx(2 / 3)
    assert table_score(GRID, [["Tên", "Số"], ["Đỗ Hà", "99"], ["Lê", "3"]]) < 1
