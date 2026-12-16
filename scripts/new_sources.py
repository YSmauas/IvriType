"""יוצר שלדי UFO ריקים לשלוש המשפחות. אינו דורס מקור קיים."""

import sys
from pathlib import Path

import ufoLib2

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from data import charset as cs  # noqa: E402

FAMILIES = ("serif", "sans", "rashi")


def make_skeleton(family):
    font = ufoLib2.Font()
    info = font.info
    info.familyName = f"IvriType {family.title()}"
    info.styleName = "Regular"
    info.versionMajor, info.versionMinor = 0, 1
    info.unitsPerEm = cs.UPM
    info.ascender, info.descender = cs.ASCENDER, cs.DESCENDER
    info.capHeight = info.xHeight = cs.LETTER_HEIGHT
    info.openTypeHheaAscender = info.openTypeOS2TypoAscender = cs.ASCENDER
    info.openTypeHheaDescender = info.openTypeOS2TypoDescender = cs.DESCENDER
    info.openTypeHheaLineGap = info.openTypeOS2TypoLineGap = 0
    info.openTypeOS2WinAscent = cs.ASCENDER
    info.openTypeOS2WinDescent = -cs.DESCENDER
    info.openTypeOS2Type = []  # fsType=0: הטמעה מלאה
    info.copyright = "Copyright (c) 2026 IvriType YSmauas"
    info.openTypeNameLicense = "MIT License"

    categories = {}
    notdef = font.newGlyph(".notdef")
    notdef.width = 500
    for cp in cs.codepoints():
        glyph = font.newGlyph(cs.glyph_name(cp))
        glyph.unicodes = [cp]
        glyph.width = 0 if cs.is_mark(cp) else (250 if cp in (0x20, 0xA0) else 550)
        categories[glyph.name] = "mark" if cs.is_mark(cp) else "base"
    for name in cs.unencoded_glyphs():
        glyph = font.newGlyph(name)
        is_mark = name == cs.SHVA_NA
        glyph.width = 0 if is_mark else 550
        categories[name] = "mark" if is_mark else "base"

    font.lib["public.openTypeCategories"] = categories
    font.lib["public.glyphOrder"] = list(font.keys())
    return font


def main():
    for family in FAMILIES:
        path = ROOT / "sources" / family / f"IvriType-{family.title()}-Regular.ufo"
        if path.exists():
            print(f"קיים, לא נדרס: {path.name}")
            continue
        make_skeleton(family).save(path)
        print(f"נוצר: {path.name}")


if __name__ == "__main__":
    main()
