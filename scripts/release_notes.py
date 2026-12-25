"""מדפיס תיאור גרסה בעברית: תיאור קבוע, והשינויים מאז התג הקודם.

    python scripts/release_notes.py v0.1.0-alpha
"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = os.environ.get("GITHUB_REPOSITORY", "YSmauas/IvriType")


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.strip()


def main():
    tag = sys.argv[1]
    tags = git("tag", "--sort=creatordate", "--merged", tag).splitlines()
    earlier = [t for t in tags if t != tag]
    span = f"{earlier[-1]}..{tag}" if earlier else tag
    changes = git("log", "--reverse", "--format=- %s", span)
    stage = "גרסת אלפא: לבדיקה בלבד, עדיין לא לשימוש בפרסום" if "alpha" in tag else (
        "גרסת בטא: להגהה ולניסוי" if "beta" in tag else "גרסה יציבה")
    extra = ROOT / "docs" / "releases" / f"{tag}.md"
    highlights = extra.read_text(encoding="utf-8") if extra.exists() else ""
    previous = earlier[-1] if earlier else None
    compare = f"**כל השינויים:** https://github.com/{REPO}/compare/{previous}...{tag}" if previous else ""
    print(f"""<div dir="rtl">

> **{stage}.**

![דוגמאות](https://github.com/{REPO}/releases/download/{tag}/specimen.png)

{highlights}
## הורדה

| קובץ | סגנון |
|---|---|
| `IvriType-Serif-Regular.ttf` | סריף קולמוסי |
| `IvriType-Sans-Regular.ttf` | ללא תגים |
| `IvriType-Rashi-Regular.ttf` | כתב רש״י |
| `IvriType-{tag}.zip` | שלושתם והרישיון |

## התקנה
מורידים קובץ TTF, לוחצים עליו לחיצה כפולה ובוחרים "התקן". בהחלפת גרסה קודמת מסירים אותה תחילה.

## תכונות
- מתיחת אותיות אהלתר״ם וד ך: `jalt` בדרגות 1 עד 3
- שווא נע: `ss06`

<details><summary>רשימת הקומיטים</summary>

{changes}

</details>

{compare}

</div>""")


if __name__ == "__main__":
    main()
