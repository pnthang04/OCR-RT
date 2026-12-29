import random
from pathlib import Path

import numpy as np
import pytest
from fontTools.ttLib import TTFont
from adapt_weights import base_letter, new_charset
from make_lines import VIET, clean, degrade, number_line, text_line
from receipt_lines import receipt_line, render_receipt
from stacked_fonts import bounds, make_stacked
from train_distill import class_map, reads_right, to_student


def test_charset_drops_han_and_adds_every_vietnamese_letter():
    old = ["中", "a", "ê", "文", "1", "ế"]
    new = new_charset(old)
    assert new[:4] == ["a", "ê", "1", "ế"]
    assert set(new) >= VIET
    assert len(new) == len(set(new))


@pytest.mark.parametrize(("char", "known", "expected"), [("ế", {"ê", "e"}, "ê"), ("ộ", {"o"}, "o"), ("Ư", {"U"}, "U")])
def test_new_letter_starts_from_closest_known_letter(char, known, expected):
    assert base_letter(char, known) == expected


def test_clean_uses_nfc_and_replaces_lookalike_letter():
    assert clean("  Vie\u0323\u0302t   \u00d0ức ") == "Việt Đức"


def test_generated_text_is_deterministic_and_not_too_long():
    corpus = ["Căn cứ Nghị định của Chính phủ về việc quản lý tài liệu lưu trữ " * 5]
    by_char = {"ẵ": ["sẵn"], "ỡ": ["đỡ"]}
    first = [text_line(random.Random(i), corpus, by_char) for i in range(200)]
    assert first == [text_line(random.Random(i), corpus, by_char) for i in range(200)]
    assert all(0 < len(text) <= 105 for text in first)
    assert any(c.isdigit() for c in number_line(random.Random(0)))


def test_degrade_keeps_image_shape_and_type():
    image = np.full((48, 300, 3), 230, np.uint8)
    for seed in range(20):
        out = degrade(image.copy(), random.Random(seed), np.random.default_rng(seed))
        assert out.shape == image.shape and out.dtype == np.uint8


def test_stacked_font_puts_tone_above_circumflex(tmp_path):
    source = Path("/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf")
    if not source.exists():
        pytest.skip("cần phông Liberation")
    target = tmp_path / "LiberationSerif-Regular-Stacked.ttf"
    assert make_stacked(source, target)
    font = TTFont(target)
    glyphs, cmap, em = font.getGlyphSet(), font.getBestCmap(), font["head"].unitsPerEm
    for base, toned in ("êế", "ôồ", "âẩ", "ĂẴ"):
        low, high = bounds(glyphs, cmap[ord(base)]), bounds(glyphs, cmap[ord(toned)])
        assert high[3] - low[3] > 0.08 * em
        assert high[2] - low[2] < 0.03 * em


def test_receipt_lines_use_known_characters_and_have_many_digits():
    known = set(Path("web/models/dict.txt").read_text(encoding="utf-8").split("\n")) | {" "}
    labels = [receipt_line(random.Random(i))[1] for i in range(5000)]
    assert all(set(text) <= known for text in labels)
    assert all(0 < len(text) <= 105 and "  " not in text for text in labels)
    assert sum(any(c.isdigit() for c in text) for text in labels) > 3000


def test_receipt_image_is_readable_size():
    candidates = [Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"), Path("C:/Windows/Fonts/arial.ttf")]
    font = next((p for p in candidates if p.exists()), None)
    if font is None:
        pytest.skip("cần phông DejaVu hoặc Arial")
    for seed in range(30):
        rng, np_rng = random.Random(seed), np.random.default_rng(seed)
        image = render_receipt(receipt_line(rng)[0], str(font), rng, np_rng, "Tổng cộng: 10,000")
        assert image.dtype == np.uint8 and image.ndim == 3 and min(image.shape[:2]) >= 16


def test_teacher_classes_are_mapped_to_student_classes():
    mapping = class_map(["a", "ế", "?"], ["ế", "x", "a"])  # trò: trống a ế ? cách; thầy: trống ế x a cách
    assert mapping.tolist() == [0, 3, 1, -1, 4]
    probs = np.array([[[0, 0, 0, 1, 0], [0, 0, 0, 1, 0], [1, 0, 0, 0, 0], [0, 0.6, 0.4, 0, 0], [0, 0, 0, 0, 1.0]]])
    mapped = to_student(probs, mapping)
    assert np.allclose(mapped.sum(-1), 1) and mapped[0, 3, 2] == 1
    assert reads_right(mapped, np.array([[1, 2, 4, 0]]), [3]).tolist() == [True]
    assert reads_right(mapped, np.array([[1, 1, 4, 0]]), [3]).tolist() == [False]
