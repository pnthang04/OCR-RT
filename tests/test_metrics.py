import numpy as np
from metrics import digits, end, norm, share_caught, strip_marks


def test_text_normalisation():
    assert norm("“Điều  1” – mục…") == '"Điều 1" - mục...'
    assert end("thuộc. ;") == "thuộc"
    assert strip_marks("Đường ẩm") == "Duong am"
    assert digits("05/3") == ["0", "5", "3"]


def test_share_caught_counts_ties_fairly():
    wrong = np.array([True, False, False, False, False] * 20)
    perfect = np.where(wrong, -1.0, 0.0)
    assert share_caught(perfect, wrong, np.random.default_rng(0))[0] == 100.0
    assert share_caught(np.zeros(100), wrong, np.random.default_rng(0))[0] == 20.0
    assert share_caught(np.zeros(100), wrong[::-1], np.random.default_rng(0))[0] == 20.0
