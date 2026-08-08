import unicodedata

from src.vintern_ocr import edit_distance, error_rate, nfc


def test_metrics_preserve_vietnamese_and_newlines():
    decomposed = "a\u0301\nB"
    assert nfc(decomposed) == unicodedata.normalize("NFC", decomposed)
    assert edit_distance("abc", "adc") == 1
    assert error_rate("abc", "adc") == 1 / 3
