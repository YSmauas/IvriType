"""בדיקות התשתית. משתמשות בריבועים זמניים בזיכרון בלבד: אינם עיצוב ואינם נשמרים."""

import io
import sys
from pathlib import Path

import pytest
import uharfbuzz as hb
import ufoLib2
from fontTools.ttLib import TTFont
from ufoLib2.objects import Anchor

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import build  # noqa: E402
import new_sources  # noqa: E402
from data import charset as cs  # noqa: E402

FAMILIES = new_sources.FAMILIES
ALEF, BET, SHVA, QAMATS_QATAN = "\u05D0", "\u05D1", "\u05B0", "\u05C7"


def box(glyph, width):
    pen = glyph.getPen()
    pen.moveTo((10, 0))
    pen.lineTo((10, 100))
    pen.lineTo((width, 100))
    pen.lineTo((width, 0))
    pen.closePath()


@pytest.fixture(scope="module")
def fixture_font():
    font = new_sources.make_skeleton("serif")
    for glyph in font:
        if glyph.name in ("space", "uni00A0"):
            continue
        level = int(glyph.name[-1]) if ".wide" in glyph.name else 0
        glyph.width += 100 * level if glyph.width else 0
        box(glyph, max(glyph.width - 10, 60))
        cp = glyph.unicodes[0] if glyph.unicodes else None
        if (cp and cs.is_mark(cp)) or glyph.name == cs.SHVA_NA:
            glyph.anchors = [Anchor(x=0, y=0, name="_bottom")]
        else:
            glyph.anchors = [Anchor(x=glyph.width // 2, y=-50, name="bottom")]
    ttf = build.compile_font(font)
    data = io.BytesIO()
    ttf.save(data)
    return data.getvalue()


def shape(data, text, features=None):
    face = hb.Face(data)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hb.Font(face), buf, features or {})
    order = TTFont(io.BytesIO(data)).getGlyphOrder()
    return [(order[i.codepoint], p) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]


def test_full_coverage(fixture_font):
    cmap = TTFont(io.BytesIO(fixture_font)).getBestCmap()
    assert set(cs.codepoints()) <= set(cmap)


def test_embeddable(fixture_font):
    assert TTFont(io.BytesIO(fixture_font))["OS/2"].fsType == 0


def test_mark_attaches_under_letter(fixture_font):
    glyphs = dict(shape(fixture_font, BET + SHVA))
    mark = glyphs["uni05B0"]
    assert mark.x_advance == 0
    assert mark.y_offset == -50


def test_shva_na_feature(fixture_font):
    assert cs.SHVA_NA not in dict(shape(fixture_font, BET + SHVA))
    assert cs.SHVA_NA in dict(shape(fixture_font, BET + SHVA, {"ss06": True}))


@pytest.mark.parametrize("level", cs.STRETCH_LEVELS)
def test_jalt_levels(fixture_font, level):
    glyphs = dict(shape(fixture_font, ALEF + QAMATS_QATAN, {"jalt": level}))
    assert cs.wide_name(ALEF, level) in glyphs


def test_release_build_rejects_empty_glyphs():
    with pytest.raises(SystemExit):
        build.compile_font(new_sources.make_skeleton("sans"))


@pytest.mark.parametrize("family", FAMILIES)
def test_sources_match_charset(family):
    path = ROOT / "sources" / family / f"IvriType-{family.title()}-Regular.ufo"
    font = ufoLib2.Font.open(path)
    expected = {cs.glyph_name(cp) for cp in cs.codepoints()} | set(cs.unencoded_glyphs())
    assert expected <= set(font.keys())
    for cp in cs.codepoints():
        assert font[cs.glyph_name(cp)].unicodes == [cp]


def compiled(family):
    path = ROOT / "sources" / family / f"IvriType-{family.title()}-Regular.ufo"
    data = io.BytesIO()
    build.compile_font(ufoLib2.Font.open(path)).save(data)
    return data.getvalue()


@pytest.mark.parametrize("family", FAMILIES)
def test_release_build_of_real_sources(family):
    data = compiled(family)
    cmap = TTFont(io.BytesIO(data)).getBestCmap()
    assert set(cs.codepoints()) <= set(cmap)


@pytest.mark.parametrize("family", FAMILIES)
def test_real_fonts_features(family):
    data = compiled(family)
    assert dict(shape(data, BET + SHVA))["uni05B0"].x_advance == 0
    assert cs.SHVA_NA in dict(shape(data, BET + SHVA, {"ss06": True}))
    for letter in "\u05D4\u05EA\u05DD\u05E8\u05D3":
        assert cs.wide_name(letter, 3) in dict(shape(data, letter, {"jalt": 3}))


def test_skeleton_marks_are_anchor_relative():
    import json

    for name in ("square",):
        glyphs = json.loads((ROOT / "data" / "skeletons" / f"{name}.json").read_text(encoding="utf-8"))["glyphs"]
        for key, g in glyphs.items():
            if "anchor" not in g or key == "uni05BC":  # הדגש הוזז שמאלה בכוונה בידי המעצב
                continue
            xs = [p[0] for path in g["paths"] for p in path["pts"]]
            ys = [p[1] for path in g["paths"] for p in path["pts"]]
            assert abs((min(xs) + max(xs)) / 2) < 5, key
            if g["anchor"] == "_bottom":
                assert max(ys) <= -60, key
            elif g["anchor"] in ("_top", "_holam", "_shindot", "_sindot"):
                assert min(ys) >= 70, key


def test_serif_outlines_cover_all_letters():
    from data import serif_outlines

    assert {f"uni{ord(c):04X}" for c in "אבגדהוזחטיכךלמםנןסעפףצץקרשת"} <= set(serif_outlines.GLYPHS)


def test_serif_outlines_are_valid():
    import skeleton

    from data import serif_outlines

    for key, (_, stretch) in serif_outlines.GLYPHS.items():
        base = skeleton.render_outline(key)
        assert not base.is_empty and base.is_valid, key
        if stretch:
            wide = skeleton.render_outline(key, 3)
            assert wide.bounds[2] - wide.bounds[0] > base.bounds[2] - base.bounds[0], key
