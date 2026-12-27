from syllable import is_syllable, odd_words


def test_valid_and_invalid_syllables():
    for word in "nghiêng Quyết giếng gì khuỷu thuở được oanh ngoằn yêu quốc gìn hoá xoong Điều".split():
        assert is_syllable(word), word
    for word in "điễḿ thànhh nghiễp quồc đươc bôt ngể́ zễ".split():
        assert not is_syllable(word), word


def test_odd_words_counts_only_marked_or_mixed_words():
    assert odd_words("Căn cứ Nghị định số 95/2017/NĐ-CP") == (1, 0)
    assert odd_words("thành phồt website l6 tháng") == (1, 1)
