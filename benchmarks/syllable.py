"""Kiểm tra một từ có phải âm tiết tiếng Việt hợp lệ không, dựa trên luật ghép âm và thanh điệu."""

import re
import unicodedata

ONSET = "ngh|ng|nh|ch|gh|gi|kh|ph|qu|th|tr|b|c|d|đ|g|h|k|l|m|n|p|r|s|t|v|x"
RIMES = set(
    """a ac ach ai am an ang anh ao ap at au ay ăc ăm ăn ăng ăp ăt âc âm ân âng âp ât âu ây e ec em en eng eo ep et
    ê êch êm ên ênh êp êt êu i ia ich iêc iêm iên iêng iêp iêt iêu im in inh ip it iu o oa oac oach oai oam oan oang
    oanh oao oap oat oay oăc oăm oăn oăng oăt oc oe oen oeo oet oi om on ong oong ooc op ot ô ôc ôi ôm ôn ông ôp ôt
    ơ ơi ơm ơn ơp ơt u ua uân uâng uât uây uc uê uêch uên uênh ui um un ung uôc uôi uôm uôn uông uôt uơ up ut uy uya
    uych uyên uyêt uyn uynh uyt uyu uyp ư ưa ưc ưi ưm ưn ưng ươc ươi ươm ươn ương ươp ươt ươu ưt ưu
    y yêm yên yêng yêt yêu""".split()
)
TONES = "\u0300\u0301\u0303\u0309\u0323"


def is_syllable(word):
    letters = unicodedata.normalize("NFD", word.lower())
    tones = [c for c in letters if c in TONES]
    if len(tones) > 1:
        return False
    plain = unicodedata.normalize("NFC", "".join(c for c in letters if c not in TONES))
    for match in (re.match(ONSET, plain), re.match("g|q", plain), None):
        rime = plain[match.end() :] if match else plain
        if rime in RIMES and not (re.search("(c|ch|p|t)$", rime) and tones and tones[0] not in "\u0301\u0323"):
            # Âm tiết kết thúc bằng c, ch, p, t bắt buộc mang thanh sắc hoặc nặng.
            return bool(tones) or not re.search("(c|ch|p|t)$", rime)
    return False


def odd_words(text):
    """Số từ có dấu tiếng Việt nhưng không phải âm tiết hợp lệ, và số từ trộn chữ với số."""
    words = re.findall(r"\w+", text)
    marked = [w for w in words if w.isalpha() and unicodedata.normalize("NFD", w.lower()) != w.lower() or "đ" in w.lower()]
    mixed = [w for w in words if re.search(r"\d", w) and re.search(r"[a-zà-ỹ]", w)]
    return sum(not is_syllable(w) for w in marked if w.isalpha()), len(mixed)
