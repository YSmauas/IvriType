"""גוזר את אותיות הסריף מתמונת הייחוס ושומר אותן ב־data/serif_outlines.json.

    pip install scikit-image scipy pillow
    python scripts/trace_serif.py

מריצים רק כשמחליפים את תמונת הייחוס. הבנייה עצמה קוראת את קובץ ה־JSON בלבד.
סופיות שאינן בתמונה (ך ם ן ף ץ) מורכבות מחלקי אותיות שבה.
"""

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from shapely.affinity import affine_transform
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from skimage import filters, measure

ROOT = Path(__file__).resolve().parent.parent
K = 8
# אות: (שמאל, ימין, שורה) בפיקסלים של התמונה. רכיב שייך לאות אם מרכזו בתחום.
ROWS = {1: (38, 127, 50), 2: (141, 222, 147)}  # (ראש חלון, קו בסיס, גובה גג)
CELLS = {
    1: {"א": (995, 1080), "ב": (917, 991), "ג": (858, 912), "ד": (799, 867), "ה": (718, 791),
        "ו": (679, 709), "ז": (625, 672), "ח": (536, 612), "ט": (458, 525), "י": (412, 443),
        "כ": (333, 401), "ל": (270, 330), "מ": (182, 258), "נ": (119, 173), "ס": (41, 124)},
    2: {"ע": (783, 869), "פ": (701, 775), "צ": (613, 694), "ק": (533, 602), "ר": (461, 516),
        "ש": (356, 446), "ת": (255, 335)},
}


def trace():
    im = Image.open(ROOT / "docs/images/serif-reference.webp").convert("L")
    a = np.array(im.resize((im.width * K, im.height * K), Image.BICUBIC), float)
    a = filters.gaussian(a, 3, preserve_range=True)
    mask = a < 125
    mask[: 30 * K] = False
    labels, _ = ndi.label(mask)
    comps = [(i + 1, s) for i, s in enumerate(ndi.find_objects(labels))
             if (labels[s] == i + 1).sum() > 300]
    out = {}
    for row, cells in CELLS.items():
        _, base, top = ROWS[row]
        scale = 600 / (base - top)
        for letter, (lo, hi) in cells.items():
            ids = [i for i, s in comps
                   if lo <= (s[1].start + s[1].stop) / 2 / K <= hi
                   and ((s[0].start / K < 138) == (row == 1))]
            m = np.pad(np.isin(labels, ids), 2).astype(float)
            geom = Polygon()
            rings = sorted(measure.find_contours(m, 0.5), key=len, reverse=True)
            for r in rings:
                r = measure.approximate_polygon(r, 2.2)
                if len(r) < 4:
                    continue
                poly = Polygon([(((x - 2) / K - lo) * scale, (base - (y - 2) / K) * scale)
                                for y, x in r]).buffer(0)
                geom = geom.symmetric_difference(poly)  # טבעת פנימית = חור
            out[letter] = geom
    return out


SLANT = 0.2   # נטיית הכתב בתמונה; מבטלים אותה כדי שהאותיות יעמדו זקופות


def upright(geom):
    return affine_transform(geom, [1, -SLANT, 0, 1, 0, 0])


def bezier(p0, p1, p2, p3, n=20):
    return [tuple((1 - t) ** 3 * p0[i] + 3 * t * (1 - t) ** 2 * p1[i]
                  + 3 * t * t * (1 - t) * p2[i] + t ** 3 * p3[i] for i in (0, 1))
            for t in (k / n for k in range(n + 1))]


def outline(start, *segments):
    """מתאר סגור מקטעי בזייה: כל קטע הוא (בקרה1, בקרה2, סוף)."""
    points, here = [start], start
    for c1, c2, end in segments:
        points += bezier(here, c1, c2, end)[1:]
        here = end
    return Polygon(points).buffer(0)


def descender(left, right, top, bottom=-255):
    """רגל של סופית: ישרה, נעשית צרה מעט, ומסתיימת בחיתוך קולמוס אלכסוני."""
    w = right - left
    return outline(
        (left, top), ((left + w / 3, top), (right - w / 3, top), (right, top)),
        ((right, top - 170), (right - w * .12, bottom + 180), (right - w * .14, bottom + 62)),
        ((right - w * .3, bottom + 34), (right - w * .52, bottom + 10), (right - w * .72, bottom)),
        ((right - w * .9, bottom + 22), (left + w * .1, bottom + 50), (left + w * .08, bottom + 76)),
        ((left + w * .06, bottom + 220), (left, top - 160), (left, top)),
    )


def right_span(shape, y):
    cut = shape.intersection(box(-400, y - 1, 1500, y + 1))
    part = max(getattr(cut, "geoms", [cut]), key=lambda p: p.bounds[2])
    return part.bounds[0], part.bounds[2]


def head_with_leg(source, cut=345):
    """ראש האות (מעל cut) ומתחתיו רגל חדשה ברוחב הקו שבמקום החיבור."""
    head = source.intersection(box(-400, cut, 1500, 1200))
    head = max(getattr(head, "geoms", [head]), key=lambda p: p.area)
    left, right = right_span(source, cut + 2)
    return unary_union([head, descender(left, right, cut + 1)]).buffer(4).buffer(-4)


def compose(g):
    g = {k: upright(v) for k, v in g.items()}
    g["ן"] = head_with_leg(g["ו"])
    g["ך"] = head_with_leg(g["ר"])

    # ק: הגג מהתמונה, ורגל שמאלית חדשה עם תג קטן בראשה
    parts = sorted(getattr(g["ק"], "geoms", [g["ק"]]), key=lambda p: p.area, reverse=True)
    roof, old = parts[0], parts[1]
    x0 = old.bounds[0]
    cap = outline((x0 + 4, 300), ((x0 + 30, 322), (x0 + 58, 345), (x0 + 74, 368)),
                  ((x0 + 84, 342), (x0 + 96, 340), (x0 + 106, 330)),
                  ((x0 + 106, 310), (x0 + 104, 300), (x0 + 102, 282)),
                  ((x0 + 70, 282), (x0 + 30, 282), (x0 + 10, 282)))
    g["ק"] = unary_union([roof, cap, descender(x0 + 10, x0 + 102, 290)]).buffer(3).buffer(-3)

    # ף: כמו ך, והלשון ממשיכה את הדופן השמאלית של הגג ומתעגלת פנימה
    x = g["ך"].bounds[0]
    tongue = outline(
        (x + 6, 420), ((x + 2, 320), (x + 40, 262), (x + 118, 262)),
        ((x + 164, 262), (x + 204, 280), (x + 222, 308)),
        ((x + 214, 322), (x + 204, 334), (x + 190, 346)),
        ((x + 168, 326), (x + 142, 318), (x + 120, 320)),
        ((x + 86, 324), (x + 74, 356), (x + 76, 420)),
    )
    g["ף"] = unary_union([g["ך"], tongue]).buffer(3).buffer(-3)

    # ץ: ראשים בגובה שאר האותיות, זרוע ימין זורמת אל הרגל
    main = outline(
        (44, 602), ((62, 578), (104, 574), (134, 556)), ((160, 540), (166, 512), (158, 484)),
        ((200, 420), (262, 366), (300, 310)), ((328, 265), (336, 200), (335, 110)),
        ((334, 20), (325, -100), (322, -195)), ((300, -225), (275, -245), (262, -255)),
        ((245, -235), (232, -215), (230, -185)), ((232, -60), (240, 40), (234, 140)),
        ((224, 260), (140, 372), (78, 466)), ((56, 476), (32, 484), (18, 496)),
        ((14, 530), (28, 572), (44, 602)),
    )
    yod = outline(
        (420, 602), ((434, 576), (466, 560), (486, 536)), ((500, 500), (470, 446), (426, 404)),
        ((388, 368), (340, 326), (296, 296)), ((276, 310), (264, 330), (256, 348)),
        ((300, 372), (352, 408), (374, 444)), ((352, 452), (338, 462), (334, 480)),
        ((352, 528), (384, 574), (420, 602)),
    )
    g["ץ"] = unary_union([main, yod]).buffer(4).buffer(-4)

    # ם: ראש הח״ית ורגליה, ובסיס אחד רציף בפינות עגולות, בלי שאריות מתחתיו
    het = g["ח"].intersection(box(-400, 100, 1500, 1200))
    cut = g["ח"].intersection(box(-400, 104, 1500, 108))
    legs = sorted(cut.geoms, key=lambda p: p.bounds[0])
    lx, rx = legs[0].bounds[0], legs[-1].bounds[2]
    base = outline(
        (lx, 112), ((lx + 90, 112), (rx - 90, 112), (rx, 112)),
        ((rx + 1, 80), (rx - 2, 40), (rx - 10, 20)), ((rx - 18, 4), (rx - 34, 0), (rx - 56, 0)),
        ((rx - 160, 0), (lx + 110, 0), (lx + 18, 0)), ((lx + 2, 0), (lx - 4, 10), (lx - 2, 26)),
        ((lx, 56), (lx, 86), (lx, 112)),
    )
    g["ם"] = unary_union([het, base]).buffer(3).buffer(-3)

    # א: מעגלים מעט את חודי התגים העליונים, כדי שלא ייראו כקוץ
    top = box(-400, 520, 1500, 1200)
    soft = g["א"].buffer(-9, quad_segs=8).buffer(9, quad_segs=8)
    g["א"] = unary_union([g["א"].difference(top), soft.intersection(top.buffer(1))]).buffer(1).buffer(-1)
    return g


def smooth(ring, rounds=2):
    """מעגל שברירים קטנים מהגזירה, ומשאיר פינות חדות."""
    pts = list(ring.coords)[:-1]
    for _ in range(rounds):
        out = []
        for i, p in enumerate(pts):
            a, b = pts[i - 1], pts[(i + 1) % len(pts)]
            u, v = (p[0] - a[0], p[1] - a[1]), (b[0] - p[0], b[1] - p[1])
            turn = abs(math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1]))
            if turn > 0.75:
                out.append(p)
            else:
                out += [(p[0] - u[0] * .25, p[1] - u[1] * .25), (p[0] + v[0] * .25, p[1] + v[1] * .25)]
        pts = out
    return pts


def main():
    letters = compose(trace())
    data = {}
    for letter, geom in letters.items():
        geom = geom.buffer(2).buffer(-2)
        geom = unary_union([Polygon(smooth(p.exterior), [smooth(i) for i in p.interiors]).buffer(0)
                            for p in getattr(geom, "geoms", [geom])]).simplify(0.8)
        parts = [p for p in getattr(geom, "geoms", [geom]) if p.area > 1500]
        data[f"uni{ord(letter):04X}"] = [
            [[[round(x), round(y)] for x, y in ring.coords] for ring in [p.exterior, *p.interiors]]
            for p in parts
        ]
    (ROOT / "data/serif_outlines.json").write_text(json.dumps(data, separators=(",", ":")) + "\n")
    print(len(data), "אותיות")


if __name__ == "__main__":
    main()
