<p align="center">
  <img src="assets/logo.png" alt="IvriType" width="128" height="128" />
</p>

<h1 align="center">IvriType</h1>

<p align="center">
  <strong>גופנים עבריים בקוד פתוח לעימוד תורני: ניקוד, טעמי מקרא ומתיחת אותיות</strong>
</p>

<p align="center">
  <a href="#מה-בונים-כאן">מה בונים כאן</a> •
  <a href="#מצב-הפרויקט">מצב הפרויקט</a> •
  <a href="#התחלה-מהירה">התחלה מהירה</a> •
  <a href="#מסמכי-הפרויקט">מסמכים</a> •
  <a href="CONTRIBUTING.md">תרומה</a> •
  <a href="#רישיון">רישיון</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="רישיון MIT" src="https://img.shields.io/badge/license-MIT-blue.svg" /></a>
  <a href="https://github.com/YSmauas/IvriType/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/YSmauas/IvriType/actions/workflows/ci.yml/badge.svg" /></a>
  <img alt="שלב: אפיון ותשתית" src="https://img.shields.io/badge/status-pre--alpha-orange.svg" />
</p>

---

**IvriType** היא פרויקט לפיתוח שלוש משפחות גופנים עבריות מקוריות, שנבנות מראש לצורכי עימוד של ספרי קודש וחידושי תורה, ומותאמות לתוכנת העימוד [TypesetOK](https://github.com/TypesetOK/typesetok).

---

## מה בונים כאן

| משפחה | ייעוד |
|---|---|
| **IvriType Serif** | טקסט רציף בספרים תורניים, חידושים וכותרות |
| **IvriType Sans** | ממשקים, מסמכים וטקסט מסך |
| **IvriType Rashi** | כתב רש״י אמיתי לפירושים והערות |

### יכולות מתוכננות

- **ניקוד מלא**, כולל הבחנה בין שווא נע לשווא נח (`ss06`) וקמץ קטן (U+05C7) בצורה מוארכת.
- **טעמי מקרא מלאים**, גם הנדירים שבמגילות ובנביאים.
- **מתיחת אותיות (אהלתר״ם)** באמצעות גליפים מורחבים אמיתיים (`jalt`), בלי עיבוי הקווים האנכיים.
- **מיקום סימנים מדויק** (`mark`/`mkmk`) לשילובי ניקוד וטעמים.
- **קובצי מקור פתוחים** (UFO) ובנייה שניתנת לשחזור.

## מצב הפרויקט

| רכיב | מצב |
|---|---|
| אפיון, רשימת תווים ותוכנית גליפים | מוכן |
| בסיס מלא לשלוש המשפחות (אותיות, סופיות, ניקוד, טעמים, ספרות, פיסוק) | **קיים, גרסה ראשונה לליטוש** |
| מתיחת אותיות (`jalt`) ושווא נע (`ss06`) | עובד טכנית, צורות לעדכון |
| סקריפט בנייה, בדיקות ו־CI | מוכן |
| ליטוש עיצובי (סריפים, ריווח, קרנינג) | טרם החל |
| גרסה להפצה | אין עדיין |

אין להכריז על תמיכה בתכונה כלשהי לפני שנבדקה על גליפים אמיתיים.

## התחלה מהירה

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest                                  # בדיקות התשתית
python scripts/build.py serif           # בניית שחרור (נכשל אם חסר גליף)
python scripts/render_ufo.py --overwrite  # יצירת הגליפים מחדש מהשלדים (דורס ציור ידני!)
```

הפלט נכתב אל `build/` ואינו נשמר ב־Git.

## מסמכי הפרויקט

| מסמך | תוכן |
|---|---|
| [SPEC.md](SPEC.md) | אפיון מלא |
| [התאמה ל־TypesetOK](docs/TYPESETOK_INTEGRATION.md) | איך התוכנה משתמשת בגופן, ומה צריך להשתנות בה |
| [כלי עריכה](docs/EDITING_TOOLS.md) | עורך השלדים של הפרויקט ותוכנות חיצוניות |
| [תוכנית גליפים](docs/GLYPH_PLAN.md) | מידות, שלבי ציור ועוגנים |
| [תהליך עבודה](docs/WORKFLOW.md) | כלים וסדר עבודה |
| [בדיקות איכות](docs/QUALITY_CHECKS.md) | מה נבדק לפני אישור |
| [משמעותם של גופנים](docs/WHY_FONTS_MATTER.md) | תודעה, רגש וציבור |
| [מבוא לגופנים](docs/FONT_BASICS.md) | מושגי יסוד |
| [CONTRIBUTING.md](CONTRIBUTING.md) | הנחיות לתורמים |

## מבנה המאגר

```text
assets/    לוגו
data/      רשימת התווים ושלדי האותיות (skeletons/)
docs/      תיעוד
scripts/   יצירת שלדים ובנייה
sources/   קובצי UFO לכל משפחה
tests/     בדיקות ומחרוזות הגהה
tools/     דף בדיקה לגופן ועורך שלדים (HTML)
build/     פלט (אינו ב־Git)
```

## רישיון

[MIT](LICENSE), לקוד, לתיעוד ולקובצי המקור. אין להעתיק למאגר מתארים, גליפים או נתוני גופן מגופנים אחרים, ואין להעתיק אליו קוד מ־TypesetOK (רישיונו שונה).
