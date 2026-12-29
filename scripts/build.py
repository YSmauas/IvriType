"""בונה קובץ TTF ממקור UFO.

    python scripts/build.py serif            # שחרור: כל הגליפים חייבים להיות מצוירים
    python scripts/build.py serif --draft    # טיוטה: כולל רק את מה שצויר
"""

import argparse
import sys
from pathlib import Path

import ufoLib2
from ufo2ft import compileTTF

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from data import charset as cs  # noqa: E402

# גליפים שמותר שיהיו ללא ציור
_BLANK_OK = {"space", "uni00A0"}


def undrawn(font):
    return [
        g.name for g in font
        if g.name not in _BLANK_OK and not g.contours and not g.components
    ]


def features(names):
    """קוד GSUB לגליפים הקיימים. את GPOS (mark/mkmk) יוצר ufo2ft מהעוגנים."""
    lines = ["languagesystem DFLT dflt;", "languagesystem hebr dflt;"]

    shva = cs.glyph_name(0x05B0)
    if shva in names and cs.SHVA_NA in names:
        lines += [
            "feature ss06 {",
            '  featureNames { name "Shva Na"; };',
            f"  sub {shva} by {cs.SHVA_NA};",
            "} ss06;",
        ]

    subs = []
    for letter in cs.STRETCH_LETTERS:
        base = cs.glyph_name(ord(letter))
        # jalt=N בוחר את החלופה ה־N, ולכן לוקחים רק רצף שלם מ־wide1
        wides = []
        for level in cs.STRETCH_LEVELS:
            name = cs.wide_name(letter, level)
            if name not in names:
                break
            wides.append(name)
        if base in names and wides:
            subs.append(f"  sub {base} from [{' '.join(wides)}];")
    if subs:
        lines += ["feature jalt {", *subs, "} jalt;"]

    lines += side_by_side(names)
    return "\n".join(lines) + "\n"


def side_by_side(names):
    """כשיש ניקוד וטעם תחת אות, מזיזים את הניקוד ימינה כדי שהזוג ימורכז."""
    accents = [f"uni{cp:04X}" for cp in (*range(0x0591, 0x05B0), 0x05BD)]
    low = {0x0591, 0x0596, 0x059A, 0x059B, 0x05A2, 0x05A3, 0x05A4, 0x05A5, 0x05A6, 0x05A7,
           0x05AA, 0x05AD, 0x05BD}
    accents = [n for n in accents if n in names and int(n[3:], 16) in low]
    vowels = [f"uni{cp:04X}" for cp in (*range(0x05B0, 0x05B9), 0x05BB, 0x05C7, 0x05C8)]
    vowels = [n for n in [*vowels, cs.SHVA_NA] if n in names]
    if not accents or not vowels:
        return []
    # ufo2ft מכניס את mark ו־mkmk במקום ההערה, ולכן ההזזה רצה אחריהם
    return [
        "feature mark {\n  # Automatic Code\n} mark;",
        f"@LOWV = [{' '.join(vowels)}];",
        f"@LOWA = [{' '.join(accents)}];",
        "feature mkmk {",
        "  # Automatic Code",
        "  lookup CENTRE_PAIR {",
        "    lookupflag UseMarkFilteringSet [@LOWV @LOWA];",
        "    pos @LOWV' <52 0 0 0> @LOWA;",
        "  } CENTRE_PAIR;",
        "} mkmk;",
    ]


def compile_font(font, draft=False):
    missing = undrawn(font)
    if missing and not draft:
        raise SystemExit(
            f"{len(missing)} גליפים טרם צוירו (למשל: {', '.join(missing[:8])}). "
            "לבניית טיוטה הוסף --draft."
        )
    for name in missing:
        if name != ".notdef":
            del font[name]
    order = [n for n in font.lib.get("public.glyphOrder", font.keys()) if n in font]
    font.lib["public.glyphOrder"] = order
    font.lib["public.openTypeCategories"] = {
        n: c for n, c in font.lib.get("public.openTypeCategories", {}).items() if n in font
    }
    font.features.text = features(set(font.keys()))
    return compileTTF(font, useProductionNames=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("family", choices=("serif", "sans", "rashi"))
    parser.add_argument("--draft", action="store_true")
    args = parser.parse_args()

    stem = f"IvriType-{args.family.title()}-Regular"
    font = ufoLib2.Font.open(ROOT / "sources" / args.family / f"{stem}.ufo")
    ttf = compile_font(font, draft=args.draft)
    out = ROOT / "build" / f"{stem}{'-draft' if args.draft else ''}.ttf"
    out.parent.mkdir(exist_ok=True)
    ttf.save(out)
    print(out.relative_to(ROOT))


if __name__ == "__main__":
    main()
