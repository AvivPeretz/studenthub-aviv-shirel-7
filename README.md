# StudentHub: Course Search API (Flask) + PyQt client

נקודת ההתחלה של **תרגיל 7** (הנדסת פיתוח מערכות, אריאל תשפ"ז).
זה הקוד שבו סיימנו את מעבדה 7. ה-Model (קטלוג, עגלה, הנחות) חשוף כ-**REST API** ב-Flask, ואותו מסך PyQt ממעבדה 6 מדבר עם השרת ב-HTTP.

## הרצה
```bash
uv venv
.venv\Scripts\activate        # Windows  (Linux/Mac: source .venv/bin/activate)
uv pip install -r requirements.txt
pytest -q                      # 71 passed

python server.py               # טרמינל 1: השרת, על http://127.0.0.1:5000
python app_remote.py           # טרמינל 2: המסך, מול השרת
python app.py                  # (המסך בלי שרת, כמו במעבדה 6)
```

## ה-API
| מתודה ונתיב | תשובות |
|---|---|
| `GET /api/v1/departments` | 200 |
| `GET /api/v1/students` | 200 |
| `GET /api/v1/courses?dept=cs&student=1` | 200 · 400 · 404 |
| `GET /api/v1/students/<id>/cart` | 200 · 404 |
| `POST /api/v1/students/<id>/cart/items` + `{"course_id": "101"}` | 201 · 409 · 404 · 400 |

```powershell
curl.exe -i "http://127.0.0.1:5000/api/v1/courses?dept=cs&student=1"
curl.exe -i -X POST http://127.0.0.1:5000/api/v1/students/1/cart/items -H "Content-Type: application/json" -d '{\"course_id\": \"101\"}'
```

## מבנה
| שכבה | קובץ | אחריות |
|---|---|---|
| Controller + View (JSON) | `server.py` | ה-Routes של Flask. ⚠️ **Fat Controller**, בכוונה (נפרק במעבדה 8) |
| Model | `services.py`, `cart_service.py`, `pricing_policy.py`, `strategies.py`, `student.py`, `data.py` | קטלוג, עגלה, הנחות. **לא השתנו** בגלל השרת |
| לקוח: Proxy | `api_client.py` | `RemoteCourseService`, `RemoteCartService`: אותן מתודות כמו ה-Model, דרך HTTP |
| לקוח: Composition Roots | `app.py` (מקומי), `app_remote.py` (מול השרת) | |
| לקוח: MVP | `gui_main.py`, `course_presenter.py`, `interfaces.py`, רכיבים | ממעבדה 6, ללא שינוי |
| בדיקות | `test_server.py` (`test_client`), `test_api_client.py`, ושאר `test_*.py` | |

## הכללים
1. כל Endpoint חדש נבדק ב-`test_server.py`, עם `app.test_client()`: **כל** קוד סטטוס שהוא יכול להחזיר.
2. התשובות תמיד JSON, גם בשגיאה.
3. לא משנים בדיקות קיימות כדי "לעבור".

## מה עושים בתרגיל
- **חוזה API משותף** (לפני הקוד)
- **STU-701**: פרטי קורס, ושגיאות JSON בכל השרת
- **STU-702**: מיון וסינון ברשימת הקורסים, עם ולידציה

הפרטים בקובץ התרגיל.
