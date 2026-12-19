"""בונה גופן הדגמה (טיוטה ראשונה) של IvriType Serif ודף הצגה.

הציור כאן בנוי בקוד מפרמטרים, כדי לבדוק כיוון עיצובי במהירות.
אינו משנה את מקורות ה־UFO האמיתיים. הפלט: build/demo/
"""

import base64
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import build  # noqa: E402
import new_sources  # noqa: E402
from data import charset as cs  # noqa: E402
from ufoLib2.objects import Anchor  # noqa: E402

TOP = 600
BAR = 62          # עובי קו אופקי (עבה)
STEM = 50         # עובי קו אנכי (דק)
BAR_Y = TOP - BAR
EXTRA = {1: 55, 2: 110, 3: 185}   # תוספת רוחב לגליפים המורחבים


def poly(pen, pts):
    pen.moveTo(pts[0])
    for p in pts[1:]:
        pen.lineTo(p)
    pen.closePath()


def circle(pen, cx, cy, r):
    k = r * 0.7071
    pts = [(cx + r, cy), (cx + k, cy + k), (cx, cy + r), (cx - k, cy + k), (cx - r, cy),
           (cx - k, cy - k), (cx, cy - r), (cx + k, cy - k)]
    # שמונה נקודות מחוץ לעקום ושמונה על העקום, בסדר עם כיוון השעון
    pen.moveTo((cx, cy + r))
    for off, on in [((cx + r, cy + r), (cx + r, cy)), ((cx + r, cy - r), (cx, cy - r)),
                    ((cx - r, cy - r), (cx - r, cy)), ((cx - r, cy + r), (cx, cy + r))]:
        pen.qCurveTo(off, on)
    pen.closePath()


def dalet(pen, w):
    right = w - 70
    poly(pen, [(40, 500), (40, TOP), (w - 30, TOP), (w - 30, BAR_Y), (right, BAR_Y),
               (right, 0), (right - STEM, 0), (right - STEM, BAR_Y), (74, BAR_Y), (74, 500)])


def resh(pen, w):
    right, r = w - 50, 170
    pen.moveTo((40, 500))
    pen.lineTo((40, TOP))
    pen.lineTo((right - r, TOP))
    pen.qCurveTo((right, TOP), (right, TOP - r))
    pen.lineTo((right, 0))
    pen.lineTo((right - STEM, 0))
    pen.lineTo((right - STEM, BAR_Y))
    pen.lineTo((74, BAR_Y))
    pen.lineTo((74, 500))
    pen.closePath()


def he(pen, w):
    dalet(pen, w)
    poly(pen, [(70, 0), (70, 420), (70 + STEM, 420), (70 + STEM, 0)])


def vav(pen, w):
    poly(pen, [(80, 0), (80, TOP), (w - 35, TOP), (w - 35, BAR_Y), (80 + STEM, BAR_Y), (80 + STEM, 0)])


def yod(pen, w):
    poly(pen, [(30, 560), (62, TOP), (w - 40, TOP), (w - 40, 330), (w - 40 - STEM, 330),
               (w - 40 - STEM, BAR_Y), (30, BAR_Y)])


LETTERS = {  # אות: (פונקציה, רוחב)
    "ד": (dalet, 520), "ר": (resh, 520), "ה": (he, 560), "ו": (vav, 250), "י": (yod, 200),
}
STRETCHABLE = "דרה"


def shva_dots(pen, square):
    for cy in (-110, -200):
        if square:
            poly(pen, [(-31, cy + 31), (31, cy + 31), (31, cy - 31), (-31, cy - 31)])
        else:
            circle(pen, 0, cy, 28)


def qamats(pen, foot):
    poly(pen, [(-72, -70), (72, -70), (72, -110), (22, -110), (22, -foot), (-22, -foot), (-22, -110), (-72, -110)])


def setglyph(font, name, draw, width=None, anchor=None):
    g = font[name]
    pen = g.getPen()
    if width is not None:
        g.width = width
    draw(pen)
    if anchor:
        g.anchors = [Anchor(x=anchor[0], y=anchor[1], name=anchor[2])]


def make():
    font = new_sources.make_skeleton("serif")
    font.info.familyName = "IvriType Demo"
    for letter, (fn, w) in LETTERS.items():
        name = cs.glyph_name(ord(letter))
        setglyph(font, name, lambda p, fn=fn, w=w: fn(p, w), w, (w // 2, 0, "bottom"))
        if letter in STRETCHABLE:
            for level, extra in EXTRA.items():
                ww = w + extra
                setglyph(font, cs.wide_name(letter, level), lambda p, fn=fn, ww=ww: fn(p, ww), ww, (ww // 2, 0, "bottom"))
    mark = (0, 0, "_bottom")
    setglyph(font, "uni05B0", lambda p: shva_dots(p, False), 0, mark)
    setglyph(font, cs.SHVA_NA, lambda p: shva_dots(p, True), 0, mark)
    setglyph(font, "uni05B8", lambda p: qamats(p, 230), 0, mark)
    setglyph(font, "uni05C7", lambda p: qamats(p, 330), 0, mark)
    return build.compile_font(font, draft=True)


HTML = """<!doctype html>
<html lang="he" dir="rtl"><head><meta charset="utf-8">
<title>IvriType Demo</title>
<style>
@font-face{font-family:"IvriType Demo";src:url(data:font/ttf;base64,__FONT__) format("truetype");}
body{font-family:system-ui,sans-serif;margin:2rem auto;max-width:60rem;padding:0 1rem;background:#fbf8f0;color:#1d1d1d}
.ctl{display:flex;gap:1.5rem;flex-wrap:wrap;align-items:center;background:#1f2a5a;color:#fff;padding:.8rem 1rem;border-radius:8px;position:sticky;top:0}
.demo{font-family:"IvriType Demo";line-height:1.5}
.grid{display:grid;grid-template-columns:repeat(5,1fr);gap:.5rem;text-align:center}
.cell{background:#fff;border:1px solid #ddd;border-radius:6px;padding:.3rem}
.cell small{display:block;font:12px system-ui;color:#666}
h2{margin-top:2rem;font-size:1.1rem}
</style></head><body>
<h1>IvriType Serif — טיוטת הדגמה</h1>
<p>ציור ראשון בקוד, כדי להכריע כיוון עיצובי. לא גופן סופי.</p>
<div class="ctl">
<label>גודל <input id="size" type="range" min="24" max="200" value="90"></label>
<label><input id="ss06" type="checkbox"> שווא נע (ss06)</label>
<label>מתיחה (jalt) <select id="jalt"><option>0</option><option>1</option><option>2</option><option>3</option></select></label>
</div>
<h2>האותיות</h2>
<div class="grid demo" id="g1"></div>
<h2>ניקוד</h2>
<div class="grid demo" id="g2"></div>
<h2>מילים</h2>
<div class="demo" id="words"></div>
<script>
const L=["ד","ר","ה","ו","י"], M=[["ְ","שווא"],["ָ","קמץ"],["ׇ","קמץ קטן"]];
const g1=document.getElementById("g1"),g2=document.getElementById("g2");
L.forEach(l=>g1.insertAdjacentHTML("beforeend",`<div class="cell">${l}</div>`));
M.forEach(([m,n])=>L.slice(0,3).forEach(l=>g2.insertAdjacentHTML("beforeend",`<div class="cell">${l}${m}<small>${n}</small></div>`)));
document.getElementById("words").innerHTML=["דוד ורד דיר","הָדָר הָרָה הָיָה","הַדְרוֹ","יהוד רוד הדר"].map(w=>`<div>${w}</div>`).join("");
const upd=()=>{const f=[];if(ss06.checked)f.push('"ss06" 1');if(+jalt.value)f.push('"jalt" '+jalt.value);
document.querySelectorAll(".demo").forEach(e=>{e.style.fontSize=size.value+"px";e.style.fontFeatureSettings=f.join(",")||"normal"})};
["size","ss06","jalt"].forEach(i=>document.getElementById(i).oninput=upd);upd();
</script></body></html>
"""


def main():
    out = ROOT / "build" / "demo"
    out.mkdir(parents=True, exist_ok=True)
    ttf = make()
    path = out / "IvriType-Demo-Serif.ttf"
    ttf.save(path)
    b64 = base64.b64encode(path.read_bytes()).decode()
    (out / "specimen.html").write_text(HTML.replace("__FONT__", b64), encoding="utf-8")
    print(path.relative_to(ROOT), path.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
