"""הופך שלדי אותיות (data/skeletons/*.json) לצורות סגורות לפי סגנון.

שלד = קווי אמצע. הסגנון קובע איך "מושכים" קו לאורכם:
  sans   קו אחיד עגול
  serif  אותיות שנגזרו מתמונת הייחוס (data/serif_outlines.json); שאר התווים בקולמוס ישר
  rashi  קולמוס משופע וחד (ניגודיות חזקה וקצוות באלכסון)
"""

import json
import math
import sys
from pathlib import Path

from shapely import transform
from shapely.affinity import rotate, scale as scaled, translate
from shapely.geometry import LineString, MultiPoint, Point, Polygon, box
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from data.latin import GLYPHS as LATIN  # noqa: E402
SKEL = ROOT / "data" / "skeletons"
TOP = 600
SERIF = json.loads((ROOT / "data" / "serif_outlines.json").read_text(encoding="utf-8"))
MARK_SCALE = {"sans": 0.62, "serif": 0.95, "rashi": 0.85}
EXTRA = {1: 55, 2: 110, 3: 185}  # תוספת הרוחב בכל דרגת מתיחה

# kind: round | nib.  nib = (אורך, עובי, זווית במעלות) של ישר־קולמוס
STYLES = {
    "sans": dict(kind="round", pen=96, sb=70, files=["square"]),
    "serif": dict(kind="nib", nib=(66, 92, 0), sb=60, files=["square"]),
    "rashi": dict(kind="nib", nib=(112, 68, 58), oval=True, sb=58, files=["rashi", "square"],
                  soft_nib=(84, 44, 80)),   # לגליפים שאין להם צורת רש״י (ספרות, פיסוק, סימנים)
}


def load(name):
    return json.loads((SKEL / f"{name}.json").read_text(encoding="utf-8"))["glyphs"]


def nib_polygon(nib, scale=1.0, oval=False):
    length, thick, angle = nib
    if oval:   # קולמוס אליפטי: קצוות רכים וזורמים
        poly = scaled(Point(0, 0).buffer(0.5, quad_segs=12), length * scale, thick * scale)
    else:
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


def chaikin(points, closed=False, n=3):
    pts = list(points[:-1]) if closed else list(points)
    for _ in range(n):
        out = [] if closed else [pts[0]]
        pairs = zip(pts, pts[1:] + ([pts[0]] if closed else []))
        for a, b in pairs:
            out += [(0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]),
                    (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1])]
        if not closed:
            out.append(pts[-1])
        pts = out
    return pts + [pts[0]] if closed else pts


def spline(points, closed=False, n=12):
    """עקומת Catmull-Rom צנטריפטלית: עוברת בנקודות ובלי פינות."""
    pts = list(points)
    if closed:
        pts = [pts[-1], *pts, pts[0], pts[1]]
    else:
        pts = [(2 * pts[0][0] - pts[1][0], 2 * pts[0][1] - pts[1][1]), *pts,
               (2 * pts[-1][0] - pts[-2][0], 2 * pts[-1][1] - pts[-2][1])]
    out = []
    for p0, p1, p2, p3 in zip(pts, pts[1:], pts[2:], pts[3:]):
        t = [0.0]
        for a, b in ((p0, p1), (p1, p2), (p2, p3)):
            t.append(t[-1] + max(math.dist(a, b), 1e-3) ** 0.5)

        def mix(a, b, ta, tb, u):
            return tuple(a[i] + (b[i] - a[i]) * (u - ta) / (tb - ta) for i in (0, 1))

        for k in range(n):
            u = t[1] + (t[2] - t[1]) * k / n
            a1, a2, a3 = mix(p0, p1, t[0], t[1], u), mix(p1, p2, t[1], t[2], u), mix(p2, p3, t[2], t[3], u)
            b1, b2 = mix(a1, a2, t[0], t[2], u), mix(a2, a3, t[1], t[3], u)
            out.append(mix(b1, b2, t[1], t[2], u))
    out.append(out[0] if closed else tuple(points[-1]))
    return out


# ספרות ולטינית: קולמוס לכל סגנון. בסריף אנכי עבה ואופקי דק, עם תגי בסיס
LATIN_PEN = {"sans": dict(r=47), "serif": dict(nib=(88, 40, 0)), "rashi": dict(nib=(102, 70, 50))}
SERIF_FEET = (0, 420, 600, 700, -200)


def render_latin(style, ch):
    cfg = LATIN_PEN[style]
    if "r" in cfg:
        hx = hy = cfg["r"]
        nib = None
    else:
        nib = nib_polygon(cfg["nib"], oval=style == "rashi")
        hx, hy = nib.bounds[2], nib.bounds[3]
    lift = lambda p: (p[0], hy + p[1] * (TOP - 2 * hy) / TOP)
    parts = []
    for path in LATIN[ch]:
        pts = [lift(p) for p in path]
        if len(pts) == 1:
            parts.append(Point(pts[0]).buffer(max(hx, hy) * 1.15, quad_segs=10))
            continue
        if nib is None:
            parts.append(LineString(pts).buffer(cfg["r"], quad_segs=10))
            continue
        dense = resample(pts)
        stamps = [translate(nib, x, y) for x, y in dense]
        parts += [unary_union([a, b]).convex_hull for a, b in zip(stamps, stamps[1:])]
        if style == "serif" and ch.isalnum() and math.dist(path[0], path[-1]) > 1:
            for i, j in ((0, 1), (-1, -2)):
                (x, y), (u, v) = path[i], path[j]
                if round(y) in SERIF_FEET and abs(v - y) > 2 * abs(u - x):
                    cy = lift((x, y))[1]
                    cy += -hy + 17 if v > y else hy - 17
                    parts.append(LineString([(x - 72, cy), (x + 72, cy)]).buffer(17, quad_segs=6))
    geom = unary_union(parts).simplify(0.7)
    return translate(geom, xoff=-geom.bounds[0])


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
    if cap == "soft":
        nib = cfg.get("soft_nib", nib)
    if len(points) == 1:
        d = 0.42 * nib[0] * scale
        x, y = points[0]
        return box(x - d * 0.8, y - d * 0.8, x + d * 0.8, y + d * 0.8) if cap == "square" else \
            Polygon([(x - d, y), (x, y + d), (x + d, y), (x, y - d)])
    base = nib_polygon(nib, scale, cfg.get("oval", False) and cap != "soft")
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


def section(geom, x):
    """חתך אנכי ב־x: רשימת מקטעי (תחתון, עליון)."""
    cut = geom.intersection(box(x - 0.5, -1000, x + 0.5, 2000))
    return sorted((p.bounds[1], p.bounds[3]) for p in getattr(cut, "geoms", [cut]) if p.area > 0)


# אותיות רש״י שגובהן מיושר; בא׳, בל׳ וביו״ד הגובה שונה בכוונה
EVEN_HEIGHT = {f"uni{ord(c):04X}" for c in "בגדהוזחטכךמםנןסעפףצץקרשת"}


def even_height(geom, key):
    """גג אחיד ב־605, ובאות בלי רגל יורדת גם תחתית אחידה ב־0."""
    _, miny, _, maxy = geom.bounds
    low = 0 if miny < -100 else miny

    def fit(xy):
        out = xy.copy()
        for row in out:
            if row[1] > low:
                row[1] = (row[1] - low) * 605 / (maxy - low)
            else:
                row[1] -= low
        return out

    return transform(geom, fit)


def cut_point(geom):
    """המקום הנוח ביותר למתוח בו: חתך נמוך ושטוח (בדרך כלל אמצע הגג)."""
    minx, _, maxx, _ = geom.bounds
    w = maxx - minx

    def score(x):
        here, a, b = section(geom, x), section(geom, x - 10), section(geom, x + 10)
        if not here or len(a) != len(b) or len(a) != len(here):
            return float("inf")
        slope = sum(abs(p[0] - q[0]) + abs(p[1] - q[1]) for p, q in zip(a, b))
        return sum(t - u for u, t in here) + 4 * slope + 0.1 * abs(x - (minx + w / 2))

    return min((minx + w * i / 100 for i in range(22, 79, 2)), key=score)


def stretch(geom, extra):
    """מותח לרוחב בלי לעבות רגליים: חותך, מזיז את החלק השמאלי וממלא את החתך."""
    x = cut_point(geom)
    left = translate(geom.intersection(box(-2000, -1000, x, 2000)), xoff=-extra)
    right = geom.intersection(box(x, -1000, 3000, 2000))
    bars = [box(x - extra - 1, lo, x + 1, hi) for lo, hi in section(geom, x)]
    return unary_union([left, right, *bars])


# קו האלכסון של א׳: x = a - b*y, וחצי עוביו
# אחריו: גובה החיבור של הזרוע הימנית ושל הרגל השמאלית לאלכסון
ALEF_DIAGONAL = {"serif": (560, 0.93, 115, 370, 330, 0, 600), "sans": (478, 0.766, 60, 272, 403, 45, 555)}


def stretch_alef(geom, extra, style):
    """מאריך את האלכסון של א׳ כשהוא נשאר ישר ונטוי.

    הקצה העליון של האלכסון זז שמאלה והתחתון נשאר. הזרוע הימנית והרגל השמאלית
    זזות כל אחת כגוש אחד, יחד עם נקודת החיבור שלה, ולכן אינן מתעבות.
    """
    top, slope, half, arm_y, leg_y, foot_y, head_y = ALEF_DIAGONAL[style]
    if style == "serif":   # ההטיה נפרסת על כל הגובה, ולכן נדרשת תוספת גדולה יותר
        extra *= 1.3

    def shear(y):
        return -extra * min(1.0, max(0.0, (y - foot_y) / (head_y - foot_y)))

    # אלכסון שטוח יותר נראה דק יותר; מרחיבים אותו אופקית ביחס ההפוך
    flat = slope + extra / (head_y - foot_y)
    thicken = math.hypot(1, flat) / math.hypot(1, slope) - 1 if style == "serif" else 0

    def move(xy):
        out = xy.copy()
        for row in out:
            x, y = row
            off = x - (top - slope * min(TOP, max(0.0, y)))
            shift = shear(y)
            limb = None
            if off > half and y > arm_y - 90:
                limb = shear(arm_y)
            elif off < -half and y < 430:
                limb = shear(leg_y)
            if limb is not None:
                w = min(1.0, (abs(off) - half) / 30)
                shift += (limb - shift) * w
            if thicken:
                shift += max(-half, min(half, off)) * thicken
            row[0] = x + shift
        return out

    return transform(geom.segmentize(8), move).simplify(0.6)


def widen(geom, extra, style, key):
    if key == "uni05D0" and style in ALEF_DIAGONAL:
        return stretch_alef(geom, extra, style)
    return stretch(geom, extra)


def render_serif(key):
    return unary_union([Polygon(rings[0], rings[1:]).buffer(0) for rings in SERIF[key]])


def render(style, key, level=0):
    """מחזיר (גאומטריה, שלד, האם_סימן). x של אותיות ממוקם כך שהקצה השמאלי ב־0."""
    ch = chr(int(key[3:], 16)) if key.startswith("uni") and len(key) == 7 else None
    if ch in LATIN:
        return render_latin(style, ch), {}, False
    if style == "serif" and key in SERIF:
        geom = render_serif(key)
        return (widen(geom, EXTRA[level], style, key) if level else geom), {}, False
    skel, fallback = pick(style, key)
    if skel is None:
        return None, None, False
    if "anchor" in skel:  # ניקוד וטעמים זהים בשלוש המשפחות: צורות הסנס
        style, fallback = "sans", False
        skel = pick(style, key)[0]
    cfg = STYLES[style]
    is_mark = "anchor" in skel
    pen = skel.get("pen", 1.0)
    if is_mark:
        pen = MARK_SCALE[style] * pen / 0.8
    hb = half_height(style)
    s = (TOP - 2 * hb) / TOP
    parts = []
    for path in skel["paths"]:
        pts = [(x, y if is_mark else hb + y * s, r) for x, y, r in path["pts"]]
        closed = path.get("closed", False)
        if closed and pts[0][:2] == pts[-1][:2]:
            pts = pts[:-1]
        coords = [(p[0], p[1]) for p in pts]
        if path.get("spline") and len(coords) > 2:
            coords = spline(coords[:-1] if closed and coords[0] == coords[-1] else coords, closed)
        elif path.get("smooth") and len(coords) > 3:
            coords = chaikin(coords, closed)
        elif len(coords) > 2 and any(p[2] for p in pts):
            coords = fillet(coords, [p[2] for p in pts], closed)
        elif closed:
            coords = coords + [coords[0]]
        cap = skel.get("cap", "soft" if (fallback and cfg["kind"] == "nib") else "round")
        parts.append(stroke_geom(coords, style, MARK_SCALE[style] * path["pen"] / 0.8 if is_mark and "pen" in path else pen, cap))
    geom = unary_union(parts).simplify(0.7)
    if style == "rashi" and key in EVEN_HEIGHT:
        geom = even_height(geom, key)
    if level and style == "rashi" and key == "uni05D0":
        # מותחים את הגוף בלבד; הראש המסתלסל נשאר שלם וזז עם חיבורו
        body, head = parts[0], unary_union(parts[1:])
        shift = -EXTRA[level] if head.bounds[0] < cut_point(body) else 0
        geom = unary_union([stretch(body, EXTRA[level]), translate(head, xoff=shift)]).simplify(0.7)
    elif level:
        geom = widen(geom, EXTRA[level], style, key)
    return geom, skel, is_mark
