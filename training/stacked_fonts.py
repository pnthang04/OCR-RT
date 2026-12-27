"""Tạo biến thể phông có dấu thanh chồng thẳng trên dấu mũ, giống Times New Roman và Arial.

Phần lớn phông miễn phí đặt dấu thanh lệch sang bên dấu mũ (ế, ồ, ẩ...). Văn bản hành chính lại dùng kiểu chồng,
nên nếu chỉ train bằng phông gốc thì model nhầm ề/ễ, ố/ỗ. Phông tạo ra chỉ dùng để vẽ dữ liệu, không phát hành.
"""

import argparse
import unicodedata
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

# Dấu thanh -> các ký tự có thể lấy hình dấu, theo thứ tự ưu tiên.
TONES = {"\u0301": "\u0301\u00b4", "\u0300": "\u0300`", "\u0309": "\u0309", "\u0303": "\u0303\u02dc"}
BASES = "âêôăÂÊÔĂ"


def bounds(glyphs, name):
    pen = BoundsPen(glyphs)
    glyphs[name].draw(pen)
    return pen.bounds


def make_stacked(source, target, gap=0.03, scale=0.9):
    """Ghi phông mới vào `target`; trả về False nếu phông không hỗ trợ."""
    font = TTFont(source)
    if "glyf" not in font:
        return False
    cmap, glyphs, em = font.getBestCmap(), font.getGlyphSet(), font["head"].unitsPerEm
    made = {}
    for base in BASES:
        plain = unicodedata.normalize("NFD", base)[0]
        if ord(base) not in cmap or ord(plain) not in cmap:
            return False
        base_box, plain_box = bounds(glyphs, cmap[ord(base)]), bounds(glyphs, cmap[ord(plain)])
        hat = DecomposingRecordingPen(glyphs)
        glyphs[cmap[ord(base)]].draw(hat)
        # Tâm của dấu mũ: trung bình các điểm nằm trên đỉnh chữ gốc.
        points = [p for _, args in hat.value for p in args if p is not None and p[1] > plain_box[3]]
        if not points:
            return False
        center = (min(p[0] for p in points) + max(p[0] for p in points)) / 2
        for tone, sources in TONES.items():
            mark = next((cmap[ord(c)] for c in sources if ord(c) in cmap and bounds(glyphs, cmap[ord(c)])), None)
            char = unicodedata.normalize("NFC", base + tone)
            if mark is None or ord(char) not in cmap:
                return False
            left, bottom, right, _ = bounds(glyphs, mark)
            pen = TTGlyphPen(None)
            hat.replay(pen)
            shape = DecomposingRecordingPen(glyphs)
            glyphs[mark].draw(shape)
            dx, dy = center - scale * (left + right) / 2, base_box[3] + gap * em - scale * bottom
            shape.replay(TransformPen(pen, (scale, 0, 0, scale, dx, dy)))
            made[cmap[ord(char)]] = (pen.glyph(), font["hmtx"][cmap[ord(base)]][0])
    for name, (glyph, width) in made.items():
        font["glyf"][name] = glyph
        glyph.recalcBounds(font["glyf"])
        font["hmtx"][name] = (width, glyph.xMin)
    for table in ("GSUB", "GPOS", "fpgm", "prep", "cvt ", "hdmx", "VDMX", "LTSH", "DSIG"):
        if table in font:
            del font[table]
    for name in font["glyf"].keys():
        glyph = font["glyf"][name]
        if hasattr(glyph, "program"):
            glyph.removeHinting()
    font.save(target)
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("fonts", nargs="+")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    done = [p for p in args.fonts if make_stacked(p, out / f"{Path(p).stem}-Stacked.ttf")]
    print(f"phông dấu chồng: {len(done)}/{len(args.fonts)}")


if __name__ == "__main__":
    main()
