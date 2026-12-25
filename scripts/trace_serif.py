"""גוזר את אותיות הסריף מתמונת הייחוס ושומר אותן ב־data/serif_outlines.json.

    pip install scikit-image scipy pillow
    python scripts/trace_serif.py

מריצים רק כשמחליפים את תמונת הייחוס. הבנייה עצמה קוראת את קובץ ה־JSON בלבד.
סופיות שאינן בתמונה (ך ם ן ף ץ) מורכבות מחלקי אותיות שבה.
"""

import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi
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


def lengthen(geom, drop, below=300):
    """מאריך את הרגל כלפי מטה (לסופיות ולק׳)."""
    def move(ring):
        return [(x - (below - y) * 0.06 if y < below else x,
                 y - drop * (below - y) / below if y < below else y) for x, y in ring.coords]
    parts = getattr(geom, "geoms", [geom])
    return unary_union([Polygon(move(p.exterior), [move(i) for i in p.interiors]).buffer(0)
                        for p in parts])


def compose(g):
    g["ק"] = lengthen(g["ק"], 130, below=60)
    g["ן"] = lengthen(g["ו"], 230)
    g["ך"] = lengthen(g["ר"], 230)
    x0, _, x1, _ = g["ח"].bounds
    w = x1 - x0
    bar = Polygon([(x0 + 8, 0), (x1 - w * 0.2, 0), (x1 - w * 0.14, 110), (x0 + 40, 122)])
    g["ם"] = unary_union([g["ח"], bar])
    g["ף"] = descend(g["פ"], 215)
    g["ץ"] = descend(g["צ"], 215)
    return g


def bezier(p0, p1, p2, p3, n=24):
    return [tuple((1 - t) ** 3 * p0[i] + 3 * t * (1 - t) ** 2 * p1[i]
                  + 3 * t * t * (1 - t) * p2[i] + t ** 3 * p3[i] for i in (0, 1))
            for t in (k / n for k in range(n + 1))]


def right_span(shape, y):
    cut = shape.intersection(box(-300, y - 1, 1500, y + 1))
    part = max(getattr(cut, "geoms", [cut]), key=lambda p: p.bounds[2])
    return part.bounds[0], part.bounds[2]


def descend(source, cut, tip_y=-255):
    """סופית: ראש האות המקורית, ומקצה הקו הימני רגל שממשיכה את כיוונו.

    הרגל מתחילה בדיוק ברוחב החתך ובאותו שיפוע, כדי שלא יישאר סימן לחיבור.
    """
    head = source.intersection(box(-300, cut, 1500, 1200))
    head = max(getattr(head, "geoms", [head]), key=lambda p: p.area)
    left, right = right_span(source, cut + 1)
    up_left, up_right = right_span(source, cut + 61)
    dl = max(-1.2, min(1.2, (left - up_left) / 60))     # שינוי x לכל יחידת ירידה
    dr = max(-1.2, min(1.2, (right - up_right) / 60))
    width = right - left
    tip = (right - width * 0.62 + dr * 30, tip_y)
    edge_right = bezier((right, cut + 1), (right + dr * 110, cut - 110),
                        (tip[0] + width * 0.55, tip_y + 190), tip)
    edge_left = bezier(tip, (tip[0] - width * 0.02, tip_y + 210),
                       (left + dl * 90, cut - 90), (left, cut + 1))
    leg = Polygon(edge_right + edge_left[1:]).buffer(0)
    return unary_union([head, leg]).buffer(3).buffer(-3)


def main():
    letters = compose(trace())
    data = {}
    for letter, geom in letters.items():
        geom = geom.buffer(2).buffer(-2).simplify(1.2)
        parts = [p for p in getattr(geom, "geoms", [geom]) if p.area > 1500]
        data[f"uni{ord(letter):04X}"] = [
            [[[round(x), round(y)] for x, y in ring.coords] for ring in [p.exterior, *p.interiors]]
            for p in parts
        ]
    (ROOT / "data/serif_outlines.json").write_text(json.dumps(data, separators=(",", ":")) + "\n")
    print(len(data), "אותיות")


if __name__ == "__main__":
    main()
