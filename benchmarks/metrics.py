"""Chuẩn hóa văn bản và thước đo dùng khi chấm 400 dòng đã soát."""

import re
import unicodedata

import numpy as np

QUOTES = str.maketrans({"“": '"', "”": '"', "„": '"', "‘": "'", "’": "'", "–": "-", "—": "-"})


def norm(s):
    s = unicodedata.normalize("NFC", s).translate(QUOTES)
    return " ".join(s.replace("…", "...").replace("''", '"').split())


def end(s):
    """Bỏ dấu câu cuối dòng."""
    return re.sub(r"[\s.,;:!?…]+$", "", s)


def digits(s):
    return re.findall(r"\d", s)


def strip_marks(s):
    s = "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c))
    return s.replace("đ", "d").replace("Đ", "D")


def share_caught(score, wrong, rng, budget=0.2):
    """Xem `budget` số dòng có điểm thấp nhất thì bắt được bao nhiêu % dòng sai, kèm khoảng 95%.

    Các dòng bằng điểm được tính theo tỉ lệ, để kết quả không phụ thuộc thứ tự dòng.
    """

    def caught(s, b):
        if not b.any():
            return np.nan
        k = budget * len(s)
        cut = np.sort(s)[max(0, int(np.ceil(k)) - 1)]
        below, tied = s < cut, s == cut
        return (b[below].sum() + b[tied].sum() * (k - below.sum()) / tied.sum()) / b.sum()

    draws = [caught(score[i], wrong[i]) for i in (rng.integers(0, len(wrong), len(wrong)) for _ in range(500))]
    low, high = np.nanpercentile(draws, [2.5, 97.5]) if wrong.any() else (np.nan, np.nan)
    return [round(100 * float(v), 1) for v in (caught(score, wrong), low, high)]
