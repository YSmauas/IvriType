"""מקור האמת לרשימת הגליפים של IvriType (משותף לשלוש המשפחות)."""

import unicodedata

UPM = 1000
ASCENDER = 920
DESCENDER = -360
LETTER_HEIGHT = 600

STRETCH_LETTERS = "אהלתרםדך"
STRETCH_LEVELS = (1, 2, 3)

# נקודות קוד שאינן משויכות בתקן בתוך הטווחים שלהלן נסוננות אוטומטית.
_RANGES = [
    (0x0591, 0x05C7),  # טעמים, ניקוד ופיסוק מקראי
    (0x05D0, 0x05EA),  # אותיות וסופיות
    (0x05EF, 0x05F4),  # יוד משולש, ליגטורות יידיש, גרש וגרשיים
]
_BASIC = " !\"#$%&'()*+,-./0123456789:;<=>?@[\\]^_`{|}~"
_EXTRA = [0x00A0, 0x00AB, 0x00B0, 0x00B7, 0x00BB, 0x00D7, 0x2013, 0x2014, 0x2018, 0x2019,
          0x201A, 0x201C, 0x201D, 0x201E, 0x2022, 0x2026, 0x20AA, 0x20AC, 0x25CC]
# ספרות, פיסוק וסימנים: נלקחים כמות שהם מגופני DejaVu (scripts/import_default.py)
DEFAULT_CODEPOINTS = sorted(cp for cp in {*map(ord, _BASIC), *_EXTRA} - {0x20, 0x00A0, 0x25CC})

# פיסוק עברי שיש לו רוחב משלו (אינו סימן משולב)
_SPACING_HEBREW = {0x05BE, 0x05C0, 0x05C3, 0x05C6}


def codepoints():
    cps = [ord(c) for c in _BASIC] + _EXTRA
    for first, last in _RANGES:
        cps += [cp for cp in range(first, last + 1) if unicodedata.name(chr(cp), None)]
    cps += EXTENSIONS
    return sorted(set(cps))


# נקודות קוד שאינן בתקן, ש־TypesetOK משתמשת בהן: שווא נע ודגש חזק
EXTENSIONS = (0x05C8, 0x05C9)


def glyph_name(cp):
    return "space" if cp == 0x20 else f"uni{cp:04X}"


def is_mark(cp):
    return 0x0591 <= cp <= 0x05C9 and cp not in _SPACING_HEBREW


def wide_name(letter, level):
    return f"{glyph_name(ord(letter))}.wide{level}"


SHVA_NA = "uni05B0.na"


def unencoded_glyphs():
    names = [SHVA_NA]
    names += [wide_name(c, n) for c in STRETCH_LETTERS for n in STRETCH_LEVELS]
    return names
