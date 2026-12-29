"""ממלא את קובצי ה־UFO בצורות שנוצרו מהשלדים (data/skeletons/*.json).

    python scripts/render_ufo.py                 # כל המשפחות, ממלא רק גליפים ריקים
    python scripts/render_ufo.py rashi --overwrite   # דורס גם גליפים מצוירים. זהירות!
"""

import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import ufoLib2
from shapely.affinity import translate
from shapely.geometry import Point, box
from shapely.geometry.polygon import orient
from ufoLib2.objects import Anchor

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import skeleton as sk  # noqa: E402
from data import charset as cs  # noqa: E402

FAMILIES = ("serif", "sans", "rashi")
DEFAULTS = json.loads((ROOT / "data/default_glyphs.json").read_text(encoding="utf-8"))
STYLE_OF = {"serif": "serif", "sans": "sans", "rashi": "rashi"}


def key_of(name):
    return "uni0020" if name == "space" else name


def draw_contours(glyph, geom):
    pen = glyph.getPen()
    for part in getattr(geom, "geoms", [geom]):
        part = orient(part, sign=-1.0)
        for ring in [part.exterior, *part.interiors]:
            pts = [(round(x), round(y)) for x, y in ring.coords[:-1]]
            dedup = [p for i, p in enumerate(pts) if i == 0 or p != pts[i - 1]]
            if len(dedup) < 3:
                continue
            pen.moveTo(dedup[0])
            for p in dedup[1:]:
                pen.lineTo(p)
            pen.closePath()


GAP = 34          # רווח בין טעם לניקוד שלצדו
KERN_GAP = 75     # הרווח הקטן ביותר שנשאר בזוג מקורבן
KERN_MAX = 120
KHAF_CLEAR = 142  # מרחק עוגן הניקוד מרגל הך׳: חצי רוחב הסימן הרחב ביותר ועוד אוויר
TIGHT_GAP = 45    # זוגות שנראים מרווחים גם אחרי הקרנינג הרגיל
TIGHT_PAIRS = {"sans": ("כל", "נע", "נס"),
               "rashi": ("עפ", "גד", "למ", "עי", "עז", "עצ", "עט", "עד")}
KERN_PAIRS = ("לב", "ני", "נד", "נז", "נל", "רב", "זב", "דב", "ךב", "ףב", "ץב")
# מקום הדגש הרצוי באות, כשבר מהרוחב ומגובה 600
DAGESH = {"א": (.5, .5), "ב": (.48, .47), "ג": (.12, .45), "ד": (.35, .42), "ה": (.45, .4),
          "ז": (.05, .42), "ח": (.5, .45), "ט": (.5, .5), "י": (-.3, .62), "כ": (.45, .47),
          "ך": (.35, .48), "ל": (.48, .55), "מ": (.52, .42), "ם": (.5, .5), "נ": (.2, .45),
          "ס": (.5, .5), "ע": (.5, .55), "פ": (.45, .35), "ף": (.45, .35), "צ": (.5, .62),
          "ק": (.55, .52), "ר": (.38, .42), "ש": (.36, .55), "ת": (.5, .45)}
OUTSIDE = "וןי"   # הדגש משמאל לאות
DOT = 27          # רדיוס נקודת הדגש
ALIASES = {"uni05C8": "uni05B0.na", "uni05C9": "uni05BC"}  # הצורה של סימן קיים


def letter_of(name):
    stem = name.split(".")[0]
    if not stem.startswith("uni05"):
        return None
    cp = int(stem[3:], 16)
    return chr(cp) if 0x05D0 <= cp <= 0x05EA else None


def band(geom, lo, hi):
    part = geom.intersection(box(-3000, lo, 3000, hi))
    return None if part.is_empty else part.bounds


def dagesh_point(geom, ch):
    minx, _, maxx, _ = geom.bounds
    w = maxx - minx
    if ch and ch in OUTSIDE:
        row = band(geom, 280, 320) or geom.bounds
        return round(row[0] - 52), 310
    fx, fy = DAGESH.get(ch, (.5, .5))
    target = (minx + fx * w, fy * 600)
    grid = [(x, y) for x in range(int(minx), int(maxx), 8) for y in range(150, 470, 8)]
    for clear in (DOT + 26, DOT + 18, DOT + 10, DOT + 4):
        free = [p for p in grid if geom.distance(Point(p)) >= clear]
        if free:
            return min(free, key=lambda p: (p[0] - target[0]) ** 2 + (p[1] - target[1]) ** 2)
    return round(target[0]), round(target[1])


def letter_anchors(geom, ch):
    minx, miny, maxx, maxy = geom.bounds
    cx = (minx + maxx) / 2
    top = max(sk.TOP, maxy)
    bx, by = cx, min(0, miny)
    if ch and ch in "דרך":  # הניקוד תחת הרגל
        row = band(geom, 80, 260)
        bx = (cx + (row[0] + row[2]) / 2) / 2 if row else cx
    if ch == "ל":
        row = band(geom, 0, 140)
        bx = (row[0] + row[2]) / 2 if row else cx
    if ch == "ך":
        # הניקוד בתוך האות, משמאל לרגל במרווח שאינו נוגע בה
        leg = band(geom, 220, 370)
        bx, by = (leg[0] if leg else maxx) - KHAF_CLEAR, 320
    if ch == "ף":
        bx = cx - 0.1 * (maxx - minx)
    if ch == "ק":
        by, bx = 0, cx + 0.1 * (maxx - minx)
    holam = (minx + 0.22 * (maxx - minx), top)
    if ch == "ל":
        neck = band(geom, 660, 800)
        if neck:
            holam = (neck[0] - 50, sk.TOP + 10)
    points = {
        "bottom": (bx, by), "top": (cx, top), "holam": holam,
        "dagesh": dagesh_point(geom, ch),
        "shindot": (maxx - 0.12 * (maxx - minx), top),
        "sindot": (minx + 0.12 * (maxx - minx), top),
    }
    return [Anchor(x=round(x), y=round(y), name=n) for n, (x, y) in points.items()]


def mark_anchors(name, kind, geom):
    """ניקוד וטעמים. טעם נצמד לצד הניקוד (side) ולא מתחתיו."""
    minx, miny, maxx, maxy = geom.bounds
    cp = int(name.split(".")[0][3:], 16)
    out = [Anchor(x=0, y=0, name=kind)]
    accent = 0x0591 <= cp <= 0x05AF or cp == 0x05BD
    if kind == "_bottom":
        if accent:
            out.append(Anchor(x=round(maxx), y=0, name="_side"))
        if not accent or cp == 0x05BD:
            out.append(Anchor(x=round(minx - GAP), y=0, name="side"))
    elif cp in (0x05B9, 0x05BA):
        out.append(Anchor(x=round(maxx + GAP), y=0, name="sidetop"))
    elif kind == "_top":
        out.append(Anchor(x=round(minx), y=0, name="_sidetop"))
        out.append(Anchor(x=0, y=round(maxy + 30), name="top"))
    return out


def kern_value(first, second, gap=KERN_GAP):
    """קרנינג לזוג (first ימני, second שמאלי) לפי המרחק בפועל בין הצורות."""
    a, b = first.geom, second.geom
    gaps = []
    for y in range(-60, 700, 15):
        r, l = band(a, y, y + 15), band(b, y - 35, y + 50)
        if r and l:
            gaps.append(second.width + r[0] - l[2])
    if not gaps:
        return 0
    return -max(0, min(KERN_MAX, round(min(gaps) - gap)))


def variants(font, ch):
    base = cs.glyph_name(ord(ch))
    return [n for n in [base, *(f"{base}.wide{i}" for i in cs.STRETCH_LEVELS)] if n in font]


def apply_kerning(font, shapes, family):
    font.kerning.clear()
    tight = TIGHT_PAIRS.get(family, ())
    for pair in KERN_PAIRS + tight:
        for a in variants(font, pair[0]):
            for b in variants(font, pair[1]):
                if a in shapes and b in shapes:
                    value = kern_value(shapes[a], shapes[b], TIGHT_GAP if pair in tight else KERN_GAP)
                    if value:
                        font.kerning[(a, b)] = value


SERIF_SIDE = 52   # מרווח צד בסריף לצלע ישרה; צלע שקועה מקבלת פחות


def side_bearings(geom, family, default):
    """מרווחי צד (שמאל, ימין). בסריף המרווח אופטי: חלל בתוך צורת האות מקרב את השכנה."""
    if family != "serif":
        return default, default
    minx, _, maxx, _ = geom.bounds
    depths = ([], [])
    for y in range(20, 600, 40):
        row = band(geom, y, y + 40)
        depths[0].append(min(200, row[0] - minx) if row else 200)
        depths[1].append(min(200, maxx - row[2]) if row else 200)
    return tuple(round(max(26, SERIF_SIDE - 0.3 * sum(d) / len(d))) for d in depths)


def fill_default(glyph, data):
    """תו ברירת מחדל: מועתק עם העקומות המקוריות, בלי עיבוד."""
    glyph.clearContours()
    glyph.clearAnchors()
    glyph.width = data["width"]
    pen = glyph.getPen()
    for op, points in data["path"]:
        getattr(pen, op)(*[tuple(p) for p in points])


def fill(font, family, overwrite):
    style = STYLE_OF[family]
    sb = sk.STYLES[style]["sb"]
    count = 0
    shapes = {}
    names = [cs.glyph_name(cp) for cp in cs.codepoints()] + cs.unencoded_glyphs()
    for name in names:
        glyph = font[name]
        if (glyph.contours or glyph.components) and not overwrite:
            continue
        default = DEFAULTS["sans" if family == "sans" else "serif"].get(name)
        if default:
            fill_default(glyph, default)
            count += 1
            continue
        level = 0
        key = key_of(name)
        if ".wide" in name:
            key, level = name.split(".wide")[0], int(name[-1])
        geom, skel, is_mark = sk.render(style, ALIASES.get(key, key), level)
        if geom is None or geom.is_empty:
            continue
        glyph.clearContours()
        glyph.clearAnchors()
        minx, miny, maxx, maxy = geom.bounds
        if is_mark:
            glyph.width = 0
            anchors = mark_anchors(name, skel["anchor"], geom)
        else:
            left, right = side_bearings(geom, family, sb) if letter_of(name) else (sb, sb)
            geom = translate(geom, xoff=left - minx)
            glyph.width = round(geom.bounds[2] + right)
            anchors = letter_anchors(geom, letter_of(name))
            shapes[name] = SimpleNamespace(geom=geom, width=glyph.width)
        draw_contours(glyph, geom)
        glyph.anchors = anchors
        count += 1
    apply_kerning(font, shapes, family)
    # שווא נע שנשמר בטקסט עצמו: שווא ואחריו U+FE00
    font.lib["public.unicodeVariationSequences"] = {"FE00": {"05B0": cs.SHVA_NA}}
    notdef = font[".notdef"]
    if overwrite or not notdef.contours:
        notdef.clearContours()
        notdef.width = 500
        ring = sk.box(60, 0, 440, 600).difference(sk.box(60 + 50, 50, 440 - 50, 550))
        draw_contours(notdef, ring)
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("family", nargs="?", choices=FAMILIES)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    for family in [args.family] if args.family else FAMILIES:
        path = ROOT / "sources" / family / f"IvriType-{family.title()}-Regular.ufo"
        font = ufoLib2.Font.open(path)
        n = fill(font, family, args.overwrite)
        font.save(path, overwrite=True)
        print(f"{family}: {n} גליפים")


if __name__ == "__main__":
    main()
