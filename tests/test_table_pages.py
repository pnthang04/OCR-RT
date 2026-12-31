import random
import sys
from pathlib import Path

import pytest

pytest.importorskip("cv2")
sys.path.insert(0, str(Path(__file__).parents[1] / "training" / "table"))
from tables import KINDS, MAX_TOKENS, cell, grid, table, tokens  # noqa: E402


class Words:
    def phrase(self, r, a, b):
        return " ".join(r.choice(["đường", "gạo", "tên"]) for _ in range(r.randint(a, b)))

    def sentence(self, r, a=25, b=110):
        return self.phrase(r, a, b) + "."


def widths(rows):
    """Số cột mỗi hàng khi tính cả phần bị ô gộp từ hàng trên che."""
    taken, out = {}, []
    for i, row in enumerate(rows):
        j = 0
        for c in row:
            while (i, j) in taken:
                j += 1
            for a in range(c["rows"]):
                for b in range(c["cols"]):
                    assert (i + a, j + b) not in taken
                    taken[i + a, j + b] = 1
        out.append(sum(k[0] == i for k in taken))
    assert max(k[0] for k in taken) == len(rows) - 1
    return out


@pytest.mark.parametrize("kind", KINDS)
def test_every_row_has_the_same_width(kind):
    for seed in range(300):
        assert len(set(widths(grid(random.Random(seed), Words(), kind)))) == 1


def test_tokens_follow_spans_and_stay_short():
    row = [cell("a", rows=2, cols=3), cell("b")]
    assert tokens([row]) == ["<tr>", "<td", ' rowspan="2"', ' colspan="3"', ">", "</td>", "<td>", "</td>", "</tr>"]
    for seed in range(100):
        page, rows, _, _ = table(random.Random(seed), Words())
        assert len(tokens(rows)) <= MAX_TOKENS
        assert page.count("<td") + page.count("<th") == sum(map(len, rows))
