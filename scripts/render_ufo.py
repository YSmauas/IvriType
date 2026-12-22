"""ממלא את קובצי ה־UFO בצורות שנוצרו מהשלדים (data/skeletons/*.json).

    python scripts/render_ufo.py                 # כל המשפחות, ממלא רק גליפים ריקים
    python scripts/render_ufo.py rashi --overwrite   # דורס גם גליפים מצוירים. זהירות!
"""

import argparse
import sys
from pathlib import Path

import ufoLib2
from shapely.affinity import translate
from shapely.geometry.polygon import orient
from ufoLib2.objects import Anchor

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import skeleton as sk  # noqa: E402
from data import charset as cs  # noqa: E402

FAMILIES = ("serif", "sans", "rashi")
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


def fill(font, family, overwrite):
    style = STYLE_OF[family]
    sb = sk.STYLES[style]["sb"]
    count = 0
    names = [cs.glyph_name(cp) for cp in cs.codepoints()] + cs.unencoded_glyphs()
    for name in names:
        glyph = font[name]
        if (glyph.contours or glyph.components) and not overwrite:
            continue
        level = 0
        key = key_of(name)
        if ".wide" in name:
            key, level = name.split(".wide")[0], int(name[-1])
        geom, skel, is_mark = sk.render(style, key, level)
        if geom is None or geom.is_empty:
            continue
        glyph.clearContours()
        glyph.clearAnchors()
        minx, miny, maxx, maxy = geom.bounds
        anchors = []
        if is_mark:
            glyph.width = 0
            anchors.append(Anchor(x=0, y=0, name=skel["anchor"]))
            if skel["anchor"] == "_bottom":
                anchors.append(Anchor(x=0, y=round(miny - 30), name="bottom"))
            elif skel["anchor"] == "_top":
                anchors.append(Anchor(x=0, y=round(maxy + 30), name="top"))
        else:
            geom = translate(geom, xoff=sb - minx)
            minx, _, maxx, _ = geom.bounds
            glyph.width = round(maxx + sb)
            cx, wd = round((minx + maxx) / 2), maxx - minx
            anchors += [
                Anchor(x=cx, y=round(min(0, miny)), name="bottom"),
                Anchor(x=cx, y=round(max(sk.TOP, maxy)), name="top"),
                Anchor(x=cx, y=300, name="dagesh"),
                Anchor(x=round(minx + 0.22 * wd), y=round(max(sk.TOP, maxy)), name="holam"),
                Anchor(x=round(maxx - 0.12 * wd), y=round(max(sk.TOP, maxy)), name="shindot"),
                Anchor(x=round(minx + 0.12 * wd), y=round(max(sk.TOP, maxy)), name="sindot"),
            ]
        draw_contours(glyph, geom)
        glyph.anchors = anchors
        count += 1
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
