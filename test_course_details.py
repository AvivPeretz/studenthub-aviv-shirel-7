# test_course_details.py - STU-701: GET /api/v1/courses/<course_id> and JSON errors for the whole server
import pytest

import server
from services import CourseService


@pytest.fixture
def client():
    return server.app.test_client()


def test_course_details_without_student(client):
    response = client.get("/api/v1/courses/202")
    assert response.status_code == 200
    assert response.get_json() == {
        "id": "202",
        "name": "Data Structures",
        "dept": "cs",
        "prereqs_text": "Intro to CS (101)",
        "price": 150.0,
        "final_price": 150.0,
    }


@pytest.mark.parametrize("student_id, final_price", [
    ("3", 112.5),   # excellent student: 25% off
    ("1", 135.0),   # cs student on a cs course: 10% off
    ("2", 150.0),   # math student on a cs course: no discount
])
def test_course_details_personal_price(client, student_id, final_price):
    response = client.get(f"/api/v1/courses/202?student={student_id}")
    assert response.status_code == 200
    assert response.get_json()["final_price"] == final_price


def test_course_not_found(client):
    response = client.get("/api/v1/courses/999")
    assert response.status_code == 404
    assert response.get_json() == {"error": "Course '999' not found"}


def test_course_details_student_not_found(client):
    response = client.get("/api/v1/courses/202?student=42")
    assert response.status_code == 404
    assert response.get_json() == {"error": "Student '42' not found"}


def test_course_checked_before_student(client):
    response = client.get("/api/v1/courses/999?student=42")
    assert response.status_code == 404
    assert response.get_json() == {"error": "Course '999' not found"}


def test_unknown_url_returns_json_404(client):
    response = client.get("/api/v1/nope")
    assert response.status_code == 404
    assert response.is_json
    assert response.get_json() == {"error": "Not found: /api/v1/nope"}


def test_method_not_allowed_returns_json_405(client):
    response = client.post("/api/v1/courses/202")
    assert response.status_code == 405
    assert response.is_json
    assert response.get_json() == {"error": "Method POST not allowed"}
    assert "GET" in response.headers["Allow"]


def test_server_bug_returns_json_500_without_details(client, monkeypatch):
    def broken(course_id):
        raise RuntimeError("secret db password")

    monkeypatch.setattr(server.course_service, "get_course", broken)
    response = client.get("/api/v1/courses/202")
    assert response.status_code == 500
    assert response.get_json() == {"error": "Internal server error"}
    body = response.get_data(as_text=True)
    assert "secret" not in body
    assert "Traceback" not in body
