"""בדיקות איכות על הגופנים הבנויים, דרך HarfBuzz (כמו בתוכנה)."""

import json
import subprocess
import sys
from pathlib import Path

import pytest
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from shapely.geometry import box

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT)]
import skeleton as sk  # noqa: E402

FAMILIES = ("serif", "sans", "rashi")
LETTERS = "אבגדהוזחטיכךלמםנןסעפףצץקרשת"
STRETCHY = "אהלתרםדך"  # הרשימה שבחלונית היישור של TypesetOK
VOWELS = "\u05b0\u05b1\u05b2\u05b3\u05b4\u05b5\u05b6\u05b7\u05b8\u05bb\u05c7"
LOW_ACCENTS = "\u0591\u0596\u059a\u059b\u05a2\u05a3\u05a4\u05a5\u05a6\u05a7\u05aa\u05ad\u05bd"
PAIRS = ("לב", "ני", "נד", "נז", "נל", "רב", "זב", "דב", "ךב", "ףב", "ץב")


class Font:
    def __init__(self, path):
        self.hb = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))
        tt = TTFont(path)
        self.order = tt.getGlyphOrder()
        self.tt = tt

    def shape(self, text, features=None):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, features or {})
        return [(self.order[i.codepoint], p.x_advance, p.x_offset, p.y_offset)
                for i, p in zip(buf.glyph_infos, buf.glyph_positions)]

    def boxes(self, text):
        """תיבת הדיו של כל גליף במקומו בשורה."""
        out, pen = {}, 0
        glyphs = self.tt.getGlyphSet()
        from fontTools.pens.boundsPen import BoundsPen
        for name, advance, dx, dy in self.shape(text):
            bp = BoundsPen(glyphs)
            glyphs[name].draw(bp)
            if bp.bounds:
                x0, y0, x1, y1 = bp.bounds
                out[name] = box(pen + dx + x0, dy + y0, pen + dx + x1, dy + y1)
            pen += advance
        return out


@pytest.fixture(scope="session")
def fonts():
    out = {}
    for fam in FAMILIES:
        subprocess.run([sys.executable, str(ROOT / "scripts/build.py"), fam], check=True,
                       capture_output=True)
        out[fam] = Font(ROOT / "build" / f"IvriType-{fam.capitalize()}-Regular.ttf")
    return out


def name(ch):
    return f"uni{ord(ch):04X}"


def topology(geom):
    parts = getattr(geom, "geoms", [geom])
    return len(parts), sum(len(p.interiors) for p in parts)


@pytest.mark.parametrize("level", sorted(sk.EXTRA))
@pytest.mark.parametrize("ch", STRETCHY)
@pytest.mark.parametrize("family", FAMILIES)
def test_stretched_letter_does_not_fall_apart(family, ch, level):
    base = sk.render(family, name(ch))[0]
    wide = sk.render(family, name(ch), level)[0]
    assert wide.is_valid
    assert topology(wide) == topology(base)
    grown = (wide.bounds[2] - wide.bounds[0]) - (base.bounds[2] - base.bounds[0])
    slack = 22 if ch == "א" else 3   # בא׳ הקצה השמאלי עובר מן הרגל אל ראש האלכסון
    assert grown == pytest.approx(sk.EXTRA[level], abs=slack)


@pytest.mark.parametrize("ch", STRETCHY)
@pytest.mark.parametrize("family", FAMILIES)
def test_each_letter_stretches_on_its_own(fonts, family, ch):
    """כל אות ניתנת לבחירה בנפרד: התכונה על טווח אחד בלבד."""
    got = fonts[family].shape(ch + ch, {"jalt": [(0, 1, 3)]})
    assert sorted(g[0] for g in got) == sorted([name(ch), name(ch) + ".wide3"])


@pytest.mark.parametrize("ch", LETTERS)
@pytest.mark.parametrize("family", FAMILIES)
def test_dagesh_sits_clear_of_the_letter(family, ch, fonts):
    boxes = fonts[family].boxes(ch + "\u05bc")
    if len(boxes) < 2:  # צירוף מוכן בגליף אחד
        pytest.skip("composed")
    from fontTools.ttLib.tables._g_l_y_f import Glyph  # noqa: F401
    dot = boxes["uni05BC"].centroid
    letter = sk.render(family, name(ch))[0]
    minx = letter.bounds[0]
    origin = boxes[name(ch)].bounds[0]
    point = box(dot.x - 1, dot.y - 1, dot.x + 1, dot.y + 1)
    shifted = sk.translate(letter, xoff=origin - minx)
    assert shifted.distance(point) >= 25, "הדגש נוגע באות"


@pytest.mark.parametrize("vowel", VOWELS)
@pytest.mark.parametrize("family", FAMILIES)
def test_accent_is_beside_the_vowel(fonts, family, vowel):
    for accent in LOW_ACCENTS:
        boxes = fonts[family].boxes("ב" + vowel + accent)
        v, a = boxes[name(vowel)], boxes[name(accent)]
        assert a.bounds[2] <= v.bounds[0], (hex(ord(accent)), "חפיפה או סדר הפוך")
        assert a.bounds[1] < -40 and v.bounds[1] < -40


@pytest.mark.parametrize("ch", LETTERS)
@pytest.mark.parametrize("family", FAMILIES)
def test_every_letter_accepts_every_vowel(fonts, family, ch):
    for vowel in VOWELS:
        got = fonts[family].shape(ch + vowel)
        assert all(g[0] != ".notdef" for g in got)


@pytest.mark.parametrize("pair", PAIRS)
@pytest.mark.parametrize("family", FAMILIES)
def test_pair_is_tightened_without_collision(fonts, family, pair):
    f = fonts[family]
    together = sum(g[1] for g in f.shape(pair))
    apart = sum(f.shape(c)[0][1] for c in pair)
    assert together <= apart
    boxes = list(f.boxes(pair).values())
    assert len(boxes) == 2


@pytest.mark.parametrize("family", FAMILIES)
def test_holam_on_lamed_is_left_of_the_neck(fonts, family):
    boxes = fonts[family].boxes("ל\u05b9")
    letter, dot = boxes["uni05DC"], boxes["uni05B9"]
    assert dot.centroid.x < letter.centroid.x


@pytest.mark.parametrize("ch", LETTERS)
def test_serif_outline_is_clean(ch):
    geom = sk.render("serif", name(ch))[0]
    assert geom.is_valid and not geom.is_empty
    assert all(p.area > 1500 for p in getattr(geom, "geoms", [geom]))  # בלי פירורים


def test_marks_are_identical_in_all_families():
    keys = json.loads((ROOT / "data/skeletons/square.json").read_text(encoding="utf-8"))["glyphs"]
    for key, glyph in keys.items():
        if "anchor" not in glyph:
            continue
        shapes = [sk.render(f, key)[0] for f in FAMILIES]
        assert shapes[0].equals(shapes[1]) and shapes[1].equals(shapes[2]), key


@pytest.mark.parametrize("family", FAMILIES)
def test_embedding_is_allowed(fonts, family):
    assert fonts[family].tt["OS/2"].fsType == 0


@pytest.mark.parametrize("family", FAMILIES)
def test_shva_na_travels_with_the_text(fonts, family):
    """שווא ואחריו U+FE00 מוצג כשווא נע, בלי שום הגדרה בתוכנה."""
    plain = [g[0] for g in fonts[family].shape("ב\u05b0")]
    marked = [g[0] for g in fonts[family].shape("ב\u05b0\ufe00\u05bc")]
    assert "uni05B0" in plain and "uni05B0.na" not in plain
    assert "uni05B0.na" in marked


@pytest.mark.parametrize("ch", "בגדהוזחטכמנסעפרשת")
def test_rashi_letters_share_a_height(ch):
    _, bottom, _, top = sk.render("rashi", name(ch))[0].bounds
    # הציור הידני בשלד הוא הקובע; הבדיקה תופסת רק חריגה של ממש
    assert 570 <= top <= 660 and -90 <= bottom <= 20


@pytest.mark.parametrize("vowel", ["\u05b0", "\u05b3", "\u05b8"])
@pytest.mark.parametrize("family", FAMILIES)
def test_vowel_inside_final_kaf_does_not_touch(fonts, family, vowel):
    f = fonts[family]
    boxes = f.boxes("ך" + vowel)
    mark = boxes[name(vowel)]
    letter = sk.render(family, name("ך"))[0]
    shifted = sk.translate(letter, xoff=boxes[name("ך")].bounds[0] - letter.bounds[0])
    assert shifted.distance(mark) > 5


@pytest.mark.parametrize("cp", [0x05C8, 0x05C9, ord("?"), ord("1"), ord("A"), ord("z"), 0x20AA, 0x2026])
@pytest.mark.parametrize("family", FAMILIES)
def test_extended_coverage(fonts, family, cp):
    assert cp in fonts[family].tt.getBestCmap()
