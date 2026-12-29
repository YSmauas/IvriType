"""מעתיק ספרות ופיסוק מגופני DejaVu כמות שהם אל data/default_glyphs.json.

    python scripts/import_default.py /usr/share/fonts/truetype/dejavu

מריצים רק כשמחליפים גרסה או מוסיפים תווים. הבנייה קוראת את קובץ ה־JSON בלבד.
הרישיון: licenses/DEJAVU.txt
"""

import json
import sys
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from data import charset as cs  # noqa: E402

SOURCES = {"sans": "DejaVuSans.ttf", "serif": "DejaVuSerif.ttf"}


def main(folder):
    data = {}
    for style, filename in SOURCES.items():
        font = TTFont(Path(folder) / filename)
        glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
        # גובה הספרות מושווה לגובה האות העברית; הצורה עצמה אינה משתנה
        pen = BoundsPen(glyphs)
        glyphs[cmap[ord("H")]].draw(pen)
        scale = cs.LETTER_HEIGHT / pen.bounds[3]
        backup = TTFont(Path(folder) / SOURCES["sans"])
        out = {}
        for cp in cs.DEFAULT_CODEPOINTS:
            source = glyphs
            name = cmap.get(cp)
            if name is None:  # תו שאין בסריף (₪) נלקח מהסנס
                source, name = backup.getGlyphSet(), backup.getBestCmap()[cp]
            pen = DecomposingRecordingPen(source)
            source[name].draw(pen)
            out[cs.glyph_name(cp)] = {
                "width": round(source[name].width * scale),
                "path": [[op, [[round(x * scale), round(y * scale)] for x, y in pts]]
                         for op, pts in pen.value],
            }
        data[style] = out
    (ROOT / "data/default_glyphs.json").write_text(
        json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")
    print(len(cs.DEFAULT_CODEPOINTS), "תווים")


if __name__ == "__main__":
    main(sys.argv[1])
