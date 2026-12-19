"""בונה גופני הדגמה (טיוטה ראשונה) לשלוש המשפחות, לבדיקת כיוון עיצובי.

הציור בנוי בקוד, בעזרת shapely, ואינו נגזר מאף גופן קיים. הפלט נכתב ל־build/demo/
ואינו משנה את מקורות ה־UFO. האותיות: ד ר ה ו י ח ת ם, ושלוש מתיחות לכל אחת מ־ד ר ה ת ם.

    python demo/make_demo.py            # כל המשפחות
    python demo/make_demo.py sans       # משפחה אחת
"""

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import build  # noqa: E402
import new_sources  # noqa: E402
from data import charset as cs  # noqa: E402
from shapely.affinity import translate  # noqa: E402
from shapely.geometry import LineString, Polygon, box  # noqa: E402
from shapely.geometry.polygon import orient  # noqa: E402
from shapely.ops import unary_union  # noqa: E402
from ufoLib2.objects import Anchor  # noqa: E402

TOP = 600
EXTRA = {1: 55, 2: 110, 3: 185}  # תוספת רוחב לגליפים המורחבים
STRETCHABLE = "דרהתם"


# ---------- כלים גאומטריים ----------

def fillet(points, radii, n=10):
    """מעגל פינות בקו שבור. radii: רדיוס לכל פינה פנימית (או מספר אחד לכולן)."""
    if isinstance(radii, (int, float)):
        radii = [radii] * (len(points) - 2)
    out = [points[0]]
    for i in range(1, len(points) - 1):
        a, b, c = map(lambda p: (float(p[0]), float(p[1])), (points[i - 1], points[i], points[i + 1]))
        r = radii[i - 1]
        da, dc = math.dist(a, b), math.dist(b, c)
        r = min(r, da * 0.5, dc * 0.5)
        if r <= 0:
            out.append(b)
            continue
        p1 = (b[0] + (a[0] - b[0]) * r / da, b[1] + (a[1] - b[1]) * r / da)
        p2 = (b[0] + (c[0] - b[0]) * r / dc, b[1] + (c[1] - b[1]) * r / dc)
        for k in range(n + 1):
            t = k / n
            out.append(((1 - t) ** 2 * p1[0] + 2 * t * (1 - t) * b[0] + t ** 2 * p2[0],
                        (1 - t) ** 2 * p1[1] + 2 * t * (1 - t) * b[1] + t ** 2 * p2[1]))
    out.append(points[-1])
    return out


def bez(p0, p1, p2, p3, n=24):
    pts = []
    for k in range(n + 1):
        t = k / n
        u = 1 - t
        pts.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return pts


def stroke(points, width, cap="round", join="round"):
    caps = {"round": 1, "flat": 2, "square": 3}
    joins = {"round": 1, "mitre": 2, "bevel": 3}
    return LineString(points).buffer(width / 2, cap_style=caps[cap], join_style=joins[join], quad_segs=10)


def arc_pts(cx, cy, r, a0, a1, n=12):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def poly(*pts):
    return Polygon(pts)


# ---------- סריף: כבד, בניגודיות מתונה, סריפים חדים ועדינים ----------

S, B = 112, 80          # עובי אנכי / אופקי (כבד, כבתמונת ההשראה)
BY = TOP - B


def s_bar(x0, x1):
    return poly((x0, BY - 28), (x0, TOP - 5), (x0 + 7, TOP), (x1, TOP), (x1 + 28, TOP + 14),
                (x1 + 26, BY + 4), (x1 + 10, BY), (x0 + 30, BY))


def s_stem(x1, top=BY + 20, width=S, flare=13):
    x0 = x1 - width
    return poly((x0 - flare, 0), (x0, 52), (x0, top), (x1, top), (x1, 52), (x1 + flare, 0))


def serif_letter(ch, w):
    xr = w - 50
    if ch == "ד":
        return unary_union([s_bar(14, xr + 22), s_stem(xr)])
    if ch == "ר":
        R, xr = 170, w - 30
        pts = [(14, BY - 28), (14, TOP - 5), (21, TOP), (xr - R, TOP)]
        pts += arc_pts(xr - R, TOP - R, R, 90, 0)[1:]
        pts += [(xr, 52), (xr + 13, 0), (xr - S - 13, 0), (xr - S, 52), (xr - S, BY), (44, BY)]
        return poly(*pts)
    if ch == "ה":
        leg = poly((60 - 13, 0), (60, 52), (60, 400), (60 + 82, 400), (60 + 82, 52), (60 + 82 + 13, 0))
        return unary_union([s_bar(14, xr + 22), s_stem(xr), leg])
    if ch in "חת":
        left = s_stem(14 + S)
        parts = [s_bar(14, xr + 22), s_stem(xr), left]
        if ch == "ת":
            parts.append(poly((14 - 44, 0), (14 - 44, 38), (14 - 14, 60), (14 + S, 60), (14 + S + 13, 0)))
        return unary_union(parts)
    if ch == "ם":
        return unary_union([s_bar(14, xr + 22), s_stem(xr), s_stem(14 + S), box(14, 0, xr, B + 2)])
    if ch == "ו":
        return unary_union([s_bar(14, 14 + S + 20), s_stem(14 + S)])
    if ch == "י":
        return poly((0, BY), (0, TOP - 22), (26, TOP), (134, TOP), (134, 330), (84, 330), (70, BY))
    raise KeyError(ch)


# ---------- סנס: קו אחיד, קצוות ופינות מעוגלים ----------

SANS_W = 84


def sans_letter(ch, w):
    xl, xr, yt, yb, h = 42, w - 42, TOP - 42, 42, SANS_W
    st = lambda pts, r=0: stroke(fillet(pts, r) if r else pts, h)  # noqa: E731
    if ch == "ד":
        return st([(xl, yt), (xr, yt), (xr, yb)], 70)
    if ch == "ר":
        return st([(xl, yt), (xr, yt), (xr, yb)], 190)
    if ch == "ה":
        return unary_union([st([(xl, yt), (xr, yt), (xr, yb)], 70), st([(xl, 42), (xl, 380)])])
    if ch == "ח":
        return st([(xl, yb), (xl, yt), (xr, yt), (xr, yb)], [80, 80])
    if ch == "ת":
        return st([(xl - 50, yb), (xl, yb), (xl, yt), (xr, yt), (xr, yb)], [30, 80, 80])
    if ch == "ם":
        return stroke(list(box(xl, yb, xr, yt).buffer(40, quad_segs=10).exterior.coords), h)
    if ch == "ו":
        return st([(w / 2, yb), (w / 2, yt)])
    if ch == "י":
        return st([(w / 2, yt), (w / 2, 320)])
    raise KeyError(ch)


# ---------- רש״י: קו מודרני בעובי בינוני, צורות חצי־קולמוסיות וקצוות חתוכים ----------

RASHI_W = 64


def rashi_letter(ch, w):
    xl, xr, yt, yb, h = 40, w - 40, TOP - 34, 34, RASHI_W
    st = lambda pts: stroke(pts, h, cap="flat")  # noqa: E731
    shoulder = lambda r: fillet([(xl, 430), (xl + 60, yt), (xr, yt), (xr, yb)], [110, r])  # noqa: E731
    if ch == "ד":
        tick = [(xr + 4, yt - 10), (xr + 54, yt + 28)]
        return unary_union([st(shoulder(150)), stroke(tick, h * 0.8, cap="flat")])
    if ch == "ר":
        return st(shoulder(190))
    if ch == "ה":
        leg = bez((xl + 40, 400), (xl + 20, 260), (xl + 36, 120), (xl + 52, yb))
        return unary_union([st(shoulder(150)), st(leg)])
    if ch in "חת":
        arch = fillet([(xl, yb), (xl, 450), (xl + 80, yt), (xr - 80, yt), (xr, 450), (xr, yb)], [60, 130, 130, 60])
        parts = [st(arch)]
        if ch == "ת":
            parts.append(st(bez((xl - 56, -40), (xl - 20, -40), (xl, -6), (xl, 70))))
        return unary_union(parts)
    if ch == "ם":
        ring = list(box(xl, yb, xr, yt).buffer(1).exterior.coords)
        loop = fillet(ring[:-1] + [ring[0], ring[1]], 210)
        return st(loop)
    if ch == "ו":
        cx = w / 2
        path = bez((cx - 14, yb), (cx - 14, 200), (cx - 4, 430), (cx + 4, 520)) + \
            bez((cx + 4, 520), (cx + 10, 580), (cx + 40, yt + 10), (cx + 66, 530))[1:]
        return st(path)
    if ch == "י":
        cx = w / 2
        return st(bez((cx - 26, 330), (cx - 20, 450), (cx + 4, 540), (cx + 40, 566)))
    raise KeyError(ch)


# ---------- סימנים ----------

def mark_shapes(style):
    soft = (lambda g: g.buffer(8, join_style=1).buffer(-8, join_style=1)) if style != "serif" else (lambda g: g)
    dots = lambda square: unary_union([  # noqa: E731
        box(-31, cy - 31, 31, cy + 31) if square else Polygon(arc_pts(0, cy, 29, 0, 360, 24))
        for cy in (-110, -200)])
    t = lambda foot: soft(unary_union([box(-72, -110, 72, -70), box(-22, -foot, 22, -105)]))  # noqa: E731
    return {"uni05B0": dots(False), cs.SHVA_NA: dots(True), "uni05B8": t(230), "uni05C7": t(330)}


# ---------- הרכבה ----------

STYLES = {
    "serif": dict(fn=serif_letter, lsb=70, rsb=70, bodies={"ד": 520, "ר": 520, "ה": 560, "ח": 560, "ת": 580, "ם": 560, "ו": 210, "י": 210}),
    "sans": dict(fn=sans_letter, lsb=80, rsb=80, bodies={"ד": 480, "ר": 480, "ה": 520, "ח": 520, "ת": 540, "ם": 520, "ו": 130, "י": 130}),
    "rashi": dict(fn=rashi_letter, lsb=70, rsb=70, bodies={"ד": 470, "ר": 470, "ה": 500, "ח": 500, "ת": 520, "ם": 500, "ו": 190, "י": 150}),
}


def draw(glyph, geom, lsb=None, rsb=0, anchor=True):
    geom = geom.simplify(0.6)
    if lsb is not None:
        minx, _, maxx, _ = geom.bounds
        geom = translate(geom, xoff=lsb - minx)
        glyph.width = int(round(geom.bounds[2] + rsb))
    pen = glyph.getPen()
    for part in getattr(geom, "geoms", [geom]):
        part = orient(part, sign=-1.0)
        for ring in [part.exterior, *part.interiors]:
            pts = [(round(x), round(y)) for x, y in ring.coords[:-1]]
            pen.moveTo(pts[0])
            for p in pts[1:]:
                pen.lineTo(p)
            pen.closePath()
    if anchor:
        glyph.anchors = [Anchor(x=glyph.width // 2, y=0, name="bottom")]


def make(style):
    cfg = STYLES[style]
    font = new_sources.make_skeleton(style)
    font.info.familyName = f"IvriType Demo {style.title()}"
    for ch, body in cfg["bodies"].items():
        name = cs.glyph_name(ord(ch))
        draw(font[name], cfg["fn"](ch, body), cfg["lsb"], cfg["rsb"])
        if ch in STRETCHABLE:
            for level, extra in EXTRA.items():
                draw(font[cs.wide_name(ch, level)], cfg["fn"](ch, body + extra), cfg["lsb"], cfg["rsb"])
    for name, geom in mark_shapes(style).items():
        font[name].width = 0
        draw(font[name], geom)
        font[name].anchors = [Anchor(x=0, y=0, name="_bottom")]
    return build.compile_font(font, draft=True)


def main():
    out = ROOT / "build" / "demo"
    out.mkdir(parents=True, exist_ok=True)
    for style in (sys.argv[1:] or STYLES):
        path = out / f"IvriType-Demo-{style.title()}.ttf"
        make(style).save(path)
        print(path.relative_to(ROOT), path.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
