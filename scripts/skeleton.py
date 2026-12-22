"""הופך שלדי אותיות (data/skeletons/*.json) לצורות סגורות לפי סגנון.

שלד = קווי אמצע. הסגנון קובע איך "מושכים" קו לאורכם:
  sans   קו אחיד עגול
  serif  קולמוס ישר רחב (ניגודיות) עם קצוות חתוכים
  rashi  קולמוס משופע וחד (ניגודיות חזקה וקצוות באלכסון)
"""

import json
import math
from pathlib import Path

from shapely.affinity import rotate, translate
from shapely.geometry import LineString, MultiPoint, Point, Polygon, box
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parent.parent
SKEL = ROOT / "data" / "skeletons"
TOP = 600
EXTRA = {1: 55, 2: 110, 3: 185}

# kind: round | nib.  nib = (אורך, עובי, זווית במעלות) של ישר־קולמוס
STYLES = {
    "sans": dict(kind="round", pen=84, sb=70, files=["square"]),
    "serif": dict(kind="nib", nib=(112, 78, 0), sb=60, files=["square"]),
    "rashi": dict(kind="nib", nib=(120, 36, 64), sb=50, files=["rashi", "square"],
                  soft_nib=(84, 44, 80)),   # לגליפים שאין להם צורת רש״י (ספרות, פיסוק, סימנים)
}


def load(name):
    return json.loads((SKEL / f"{name}.json").read_text(encoding="utf-8"))["glyphs"]


def nib_polygon(nib, scale=1.0):
    length, thick, angle = nib
    poly = box(-length * scale / 2, -thick * scale / 2, length * scale / 2, thick * scale / 2)
    return rotate(poly, angle, origin=(0, 0))


def fillet(points, radii, closed=False, n=10):
    pts = [(float(p[0]), float(p[1])) for p in points]
    k = len(pts)
    out = []
    rng = range(k) if closed else range(1, k - 1)
    if not closed:
        out.append(pts[0])
    for i in rng:
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % k]
        r = radii[i]
        da, dc = math.dist(a, b), math.dist(b, c)
        r = min(r, da * (0.5 if (closed or i > 1) else 1.0), dc * (0.5 if (closed or i < k - 2) else 1.0))
        if r <= 0.5 or da == 0 or dc == 0:
            out.append(b)
            continue
        p1 = (b[0] + (a[0] - b[0]) * r / da, b[1] + (a[1] - b[1]) * r / da)
        p2 = (b[0] + (c[0] - b[0]) * r / dc, b[1] + (c[1] - b[1]) * r / dc)
        for j in range(n + 1):
            t = j / n
            out.append(((1 - t) ** 2 * p1[0] + 2 * t * (1 - t) * b[0] + t ** 2 * p2[0],
                        (1 - t) ** 2 * p1[1] + 2 * t * (1 - t) * b[1] + t ** 2 * p2[1]))
    if not closed:
        out.append(pts[-1])
    else:
        out.append(out[0])
    return out


def resample(points, step=9.0):
    out = [points[0]]
    for a, b in zip(points, points[1:]):
        d = math.dist(a, b)
        m = max(1, int(d // step))
        for j in range(1, m + 1):
            t = j / m
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def stroke_geom(points, style, scale, cap):
    cfg = STYLES[style]
    if cfg["kind"] == "round":
        r = cfg["pen"] * scale / 2
        if len(points) == 1:
            x, y = points[0]
            return box(x - r, y - r, x + r, y + r) if cap == "square" else Point(x, y).buffer(r, quad_segs=10)
        cs = 3 if cap == "square" else 1
        return LineString(points).buffer(r, cap_style=cs, join_style=1, quad_segs=10)
    nib = cfg["nib"]
    if scale != 1.0 or cap == "soft":
        nib = cfg.get("soft_nib", nib) if cap == "soft" else nib
    base = nib_polygon(nib, scale)
    pts = resample(points) if len(points) > 1 else points
    stamps = [translate(base, x, y) for x, y in pts]
    if len(stamps) == 1:
        return stamps[0]
    hulls = [unary_union([a, b]).convex_hull for a, b in zip(stamps, stamps[1:])]
    return unary_union(hulls)


def half_height(style):
    cfg = STYLES[style]
    if cfg["kind"] == "round":
        return cfg["pen"] / 2
    return max(y for _, y in nib_polygon(cfg["nib"]).exterior.coords)


def pick(style, key, cache={}):
    """מחזיר (גליף שלד, האם נלקח מקובץ הגיבוי) או None."""
    for i, name in enumerate(STYLES[style]["files"]):
        data = cache.setdefault(name, load(name))
        if key in data:
            return data[key], i > 0
    return None, False


def render(style, key, level=0):
    """מחזיר (גאומטריה, שלד, האם_סימן). x של אותיות ממוקם כך שהקצה השמאלי ב־0."""
    skel, fallback = pick(style, key)
    if skel is None:
        return None, None, False
    cfg = STYLES[style]
    is_mark = "anchor" in skel
    pen = skel.get("pen", 1.0)
    hb = half_height(style)
    s = (TOP - 2 * hb) / TOP
    extra = EXTRA.get(level, 0)
    st = skel.get("stretch")
    parts = []
    for path in skel["paths"]:
        pts = []
        for x, y, r in path["pts"]:
            if extra and st:
                if st["dir"] == "left" and x <= st["thr"]:
                    x -= extra
                elif st["dir"] == "right" and x > st["thr"]:
                    x += extra
            pts.append((x, y if is_mark else hb + y * s, r))
        closed = path.get("closed", False)
        if closed and pts[0][:2] == pts[-1][:2]:
            pts = pts[:-1]
        coords = [(p[0], p[1]) for p in pts]
        if len(coords) > 2 and any(p[2] for p in pts):
            coords = fillet(coords, [p[2] for p in pts], closed)
        elif closed:
            coords = coords + [coords[0]]
        cap = skel.get("cap", "soft" if (fallback and cfg["kind"] == "nib") else "round")
        parts.append(stroke_geom(coords, style, pen, cap))
    geom = unary_union(parts).simplify(0.7)
    return geom, skel, is_mark
