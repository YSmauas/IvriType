"""מדפיס תיאור גרסה בעברית: תיאור קבוע, והשינויים מאז התג הקודם.

    python scripts/release_notes.py v0.1.0-alpha
"""

import subprocess
import sys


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
    print(f"""# IvriType {tag}

**{stage}.**

גופן עברי פתוח בשלושה סגנונות, עם ניקוד, טעמים ואותיות מתוחות (אהלתר״ם וד, ך).

## הקבצים
- `IvriType-Serif-Regular.ttf`: סריף קלאסי
- `IvriType-Sans-Regular.ttf`: ללא תגים (סנס)
- `IvriType-Rashi-Regular.ttf`: כתב רש״י
- `IvriType-{tag}.zip`: שלושת הגופנים יחד

## התקנה
מורידים קובץ TTF, לוחצים עליו לחיצה כפולה ובוחרים "התקן".

## תכונות
- מתיחת אותיות: `jalt` (שלוש דרגות)
- שווא נע: `ss06`

## ידוע וחסר
הריווח בין זוגות אותיות (קרנינג) טרם כוונן, ומיקום הניקוד והטעמים טרם נבדק על כל הצירופים.

## שינויים בגרסה זו
{changes}
""")


if __name__ == "__main__":
    main()
