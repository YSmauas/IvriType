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
  <img alt="שלב: אלפא" src="https://img.shields.io/badge/status-alpha-orange.svg" />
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

### מה יש היום

- **ניקוד וטעמים מלאים**, זהים בשלוש המשפחות. טעם תחתון מוצב לצד הניקוד ולא תחתיו.
- **דגש** במקום המותאם לכל אות.
- **מתיחת אותיות אהלתר״ם וכן ד ך** בשלוש דרגות (`jalt`), בלי לעבות את הרגליים, וכל אות בנפרד.
- **שווא נע** (`ss06`) וקמץ קטן בצורה מוארכת.
- **קרנינג** לזוגות לב, ני, נד, נז, רב, זב, דב ועוד, ובסנס וברש״י לזוגות נוספים שנמצאו בהגהה.
- **ספרות, פיסוק וסימנים** בצורת ברירת המחדל של DejaVu, כלולים בשלושת הגופנים.
- **תמיכה בקידודי TypesetOK:** שווא נע (U+05C8) ודגש חזק (U+05C9).
- **בדיקות איכות אוטומטיות** ב־HarfBuzz בכל קומיט.

![דוגמאות](docs/images/specimen.png)

דפי דוגמה מעימוד אמיתי (מגרסה 0.3): [סריף](docs/samples/ner-chanukah-serif.pdf), [סנס](docs/samples/ner-chanukah-sans.pdf), [רש״י](docs/samples/ner-chanukah-rashi.pdf).

## מצב הפרויקט

**אלפא.** הגופנים מתאימים לבדיקה ולהגהה, ועדיין לא לדפוס. חסרים קרנינג מלא לכל הזוגות ובדיקה בתוכנות עימוד שונות. הורדה: [Releases](../../releases).

## התחלה מהירה

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest                                  # בדיקות התשתית
python scripts/build.py serif           # בניית שחרור (נכשל אם חסר גליף)
python scripts/render_ufo.py --overwrite  # יצירת הגליפים מחדש מהמקורות (דורס ציור ידני!)
```

בהרצה ראשונה: קודם `render_ufo.py`, אחר כך `pytest` ו־`build.py`.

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
data/      רשימת התווים, שלדי האותיות ומתארי הסריף
docs/      תיעוד
scripts/   יצירת שלדים ובנייה
sources/   קובצי UFO לכל משפחה
tests/     בדיקות ומחרוזות הגהה
tools/     דף בדיקה לגופן ועורך שלדים (HTML)
build/     פלט (אינו ב־Git)
```

## רישיון

[MIT](LICENSE), לקוד, לתיעוד ולקובצי המקור.

**חריג אחד:** הספרות, הפיסוק והסימנים נלקחו כמות שהם מגופני DejaVu, והם כפופים ל[רישיון Bitstream Vera](licenses/DEJAVU.txt). יש לצרף את קובץ הרישיון בכל הפצה של הגופנים.

מלבד זאת אין להעתיק למאגר מתארים, גליפים או נתוני גופן מגופנים אחרים, ואין להעתיק אליו קוד מ־TypesetOK (רישיונו שונה).
