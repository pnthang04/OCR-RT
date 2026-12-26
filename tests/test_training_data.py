import random

import numpy as np
import pytest
from adapt_weights import base_letter, new_charset
from make_lines import VIET, clean, degrade, number_line, text_line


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
