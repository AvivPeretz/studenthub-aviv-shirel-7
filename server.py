# server.py - StudentHub כשירות רשת (Flask)
#
# MVC בצד השרת:
#   Model      = services.py, cart_service.py, pricing_policy.py   <- לא שינינו בהם אף שורה!
#   Controller = הפונקציות עם @app.get / @app.post: קלט HTTP -> קריאה ל-Model -> תשובת HTTP
#   View       = ה-JSON שחוזר ללקוח (אין כאן HTML)
#
# הרצה:  python server.py      ואז בדפדפן: http://127.0.0.1:5000/api/v1/courses?dept=cs&student=1
#
# ⚠️ בכוונה: הכול בקובץ אחד, האובייקטים גלובליים, והקונטרולרים עושים "קצת יותר מדי"
#    (ולידציה, חיפוש סטודנט, תמחור, המרה ל-JSON). זה ה-Fat Controller. מעבדה 8 תפרק אותו לשכבות.
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from cart_service import AddResult, CartService
from course_query import apply_course_query, parse_course_query
from data import COURSES_DB
from pricing_policy import choose_pricing_strategy, final_price_for
from services import CourseService
from student import Student

app = Flask(__name__)

# --- הרכבה: אובייקטים גלובליים. כל הבקשות, מכל הלקוחות, חולקות אותם ---
course_service = CourseService(db=COURSES_DB)
cart = CartService(course_service)
students = {s.id: s for s in [
    Student("1", "Dana", "cs"),
    Student("2", "Yossi", "math"),
    Student("3", "Noa", "cs", is_excellent=True),
]}


# ---------- משאב: מחלקות ----------
@app.get("/api/v1/departments")
def list_departments():
    return jsonify(course_service.get_departments()), 200


# ---------- משאב: סטודנטים ----------
@app.get("/api/v1/students")
def list_students():
    return jsonify([
        {"id": s.id, "name": s.name, "department": s.department, "is_excellent": s.is_excellent}
        for s in students.values()
    ]), 200


# ---------- משאב: קורסים ----------
@app.get("/api/v1/courses")
def list_courses():
    """GET /api/v1/courses?dept=cs&student=1   (student אופציונלי: מחיר אישי)"""
    # 1. קלט מה-URL
    dept = request.args.get("dept")
    if not dept:
        return jsonify({"error": "Missing 'dept' query parameter"}), 400

    # STU-702: sort, order and price_max. All problems are returned together.
    query, errors = parse_course_query(request.args)
    if errors:
        return jsonify({"error": "Invalid query parameters", "details": errors}), 400

    student_id = request.args.get("student")
    student = students.get(student_id)
    if student_id and student is None:
        return jsonify({"error": f"Student '{student_id}' not found"}), 404

    # 2. קריאה ל-Model
    courses = course_service.find_courses_by_dept(dept)
    if courses is None:                       # מחלקה שלא קיימת = 404
        return jsonify({"error": f"Department '{dept}' not found"}), 404
                                              # מחלקה ריקה = 200 עם [] (לא 404!)

    # 3. בניית ה-View (JSON)   ⚠️ Fat Controller: תמחור (לוגיקה עסקית) בתוך הקונטרולר
    result = []
    for course in courses:
        final_price = course["price"]
        if student:
            strategy = choose_pricing_strategy(student, dept)
            final_price = course_service.calculate_price(strategy, course["price"])
        result.append({
            "id": course["id"],
            "name": course["name"],
            "prereqs": course["prereqs"],
            "prereqs_text": course_service.get_formatted_prereqs(course),
            "price": float(course["price"]),
            "final_price": float(final_price),
        })
    return jsonify(apply_course_query(result, query)), 200


# ---------- משאב: העגלה של סטודנט ----------
def _cart_json(student: Student) -> dict:
    items = cart.items(student)
    return {
        "student_id": student.id,
        "items": [{"course_id": i.course_id, "name": i.name, "final_price": i.final_price}
                  for i in items],
        "count": len(items),
        "total": cart.total(student),
    }


@app.get("/api/v1/students/<student_id>/cart")
def get_cart(student_id):
    student = students.get(student_id)
    if student is None:
        return jsonify({"error": f"Student '{student_id}' not found"}), 404
    return jsonify(_cart_json(student)), 200


@app.post("/api/v1/students/<student_id>/cart/items")
def add_to_cart(student_id):
    """POST /api/v1/students/1/cart/items   עם גוף JSON: {"course_id": "101"}"""
    # 1. קלט: מה-URL ומגוף הבקשה
    student = students.get(student_id)
    if student is None:
        return jsonify({"error": f"Student '{student_id}' not found"}), 404

    body = request.get_json(silent=True)      # silent: גוף שאינו JSON -> None, ולא חריגה
    if not isinstance(body, dict) or "course_id" not in body:
        return jsonify({"error": "Body must be JSON like {\"course_id\": \"101\"}"}), 400
    course_id = str(body["course_id"])

    # 2. קריאה ל-Model. ה-Model מחזיר "מה קרה" (AddResult)...
    result = cart.add(student, course_id)

    # 3. ...והקונטרולר מתרגם לשפה של HTTP (כמו שה-Presenter תרגם להודעה על הכרטיס)
    if result is AddResult.ADDED:
        location = f"/api/v1/students/{student.id}/cart"
        return jsonify({"result": result.value, **_cart_json(student)}), 201, {"Location": location}
    if result is AddResult.ALREADY_IN_CART:
        return jsonify({"result": result.value,
                        "error": f"Course '{course_id}' is already in the cart"}), 409
    return jsonify({"result": result.value,
                    "error": f"Course '{course_id}' not found"}), 404


# ---------- STU-701: one course ----------
@app.get("/api/v1/courses/<course_id>")
def get_course(course_id):
    """GET /api/v1/courses/202?student=3   (student is optional: personal price)"""
    course = course_service.get_course(course_id)
    if course is None:
        return jsonify({"error": f"Course '{course_id}' not found"}), 404

    student_id = request.args.get("student")
    student = students.get(student_id)
    if student_id and student is None:
        return jsonify({"error": f"Student '{student_id}' not found"}), 404

    return jsonify({
        "id": course["id"],
        "name": course["name"],
        "dept": course["dept"],
        "prereqs_text": course_service.get_formatted_prereqs(course),
        "price": float(course["price"]),
        "final_price": float(final_price_for(student, course["dept"], course["price"])),
    }), 200


# ---------- STU-701: errors are always JSON ----------
@app.errorhandler(HTTPException)
def handle_http_error(error):
    """404, 405 and any other HTTP error from Flask, as JSON instead of HTML."""
    if error.code == 404:
        message = f"Not found: {request.path}"
    elif error.code == 405:
        message = f"Method {request.method} not allowed"
    else:
        message = error.name
    headers = {}
    if error.code == 405 and error.valid_methods:
        headers["Allow"] = ", ".join(error.valid_methods)
    return jsonify({"error": message}), error.code, headers


@app.errorhandler(Exception)
def handle_unexpected_error(error):
    """A bug in the server. Log the details here, but never send them to the client."""
    app.logger.exception("Unhandled error")
    return jsonify({"error": "Internal server error"}), 500


if __name__ == "__main__":
    app.run(debug=True)
