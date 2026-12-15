# test_api_client.py - בודקים את ה-Proxy מול השרת האמיתי (server.py), בלי רשת
#
# FlaskHttp נראה כמו הספרייה requests (get/post שמחזירים תשובה עם status_code ו-json()),
# אבל שולח כל בקשה ישר ל-Flask test_client. מזריקים אותו ל-Proxy במקום requests.
from unittest.mock import Mock

import pytest

import server
from api_client import ApiError, RemoteCartService, RemoteCourseService, fetch_students
from cart_service import AddResult, CartItem, CartService
from course_presenter import CoursePresenter
from interfaces import ICourseView


class _Response:
    def __init__(self, flask_response):
        self.status_code = flask_response.status_code
        self._data = flask_response.get_json()

    def json(self):
        return self._data


class FlaskHttp:
    def __init__(self, client):
        self._client = client

    def get(self, url, params=None, timeout=None):
        return _Response(self._client.get(url, query_string=params))

    def post(self, url, json=None, timeout=None):
        return _Response(self._client.post(url, json=json))


@pytest.fixture(autouse=True)
def fresh_cart(monkeypatch):
    monkeypatch.setattr(server, "cart", CartService(server.course_service))   # אותו טלאי כמו ב-test_server


@pytest.fixture
def http():
    return FlaskHttp(server.app.test_client())


@pytest.fixture
def students(http):
    return fetch_students("", http=http)


def test_fetch_students_builds_student_objects(students):
    assert students["3"].name == "Noa"
    assert students["3"].is_excellent is True


def test_remote_catalog_matches_contract(http):
    remote = RemoteCourseService("", http=http)
    assert remote.get_departments() == ["cs", "math"]
    assert remote.find_courses_by_dept("physics") is None          # אותו חוזה כמו המקומי
    assert remote.find_courses_by_dept("cs")[1]["id"] == "202"


def test_add_result_survives_the_round_trip(http, students):
    """AddResult -> קוד HTTP (בשרת) -> AddResult (בלקוח)."""
    cart = RemoteCartService("", http=http)
    dana = students["1"]
    assert cart.add(dana, "101") is AddResult.ADDED
    assert cart.add(dana, "101") is AddResult.ALREADY_IN_CART
    assert cart.add(dana, "999") is AddResult.UNKNOWN_COURSE
    assert cart.items(dana) == [CartItem("101", "Intro to CS", 90.0)]
    assert cart.total(dana) == 90.0


def test_presenter_shows_the_same_screen_local_or_remote(http, students):
    """הוכחה: אותו Presenter, Model מקומי מול Model מרוחק -> בדיוק אותן קריאות למסך."""
    def screen_calls(course_service, cart_service):
        view = Mock(spec=ICourseView)
        view.get_selected_student_id.return_value = "1"
        view.get_selected_department.return_value = "cs"
        presenter = CoursePresenter(view, course_service, cart_service, students)
        presenter.start()
        presenter.on_add_clicked("202")
        return view.mock_calls

    local = screen_calls(server.course_service, CartService(server.course_service))
    remote = screen_calls(RemoteCourseService("", http=http), RemoteCartService("", http=http))
    assert remote == local


# ---------- Bonus: RemoteCourseService.get_course (one course, through HTTP) ----------
def test_remote_get_course_without_student(http):
    course = RemoteCourseService("", http=http).get_course("202")
    assert course["name"] == "Data Structures"
    assert course["dept"] == "cs"
    assert course["final_price"] == course["price"] == 150.0


def test_remote_get_course_with_student_has_personal_price(http):
    course = RemoteCourseService("", http=http).get_course("202", student_id="3")
    assert course["final_price"] == 112.5


def test_remote_get_course_unknown_course_returns_none(http):
    assert RemoteCourseService("", http=http).get_course("999") is None


def test_remote_get_course_unknown_student_raises(http):
    with pytest.raises(ApiError, match="Student '42' not found"):
        RemoteCourseService("", http=http).get_course("202", student_id="42")


def test_remote_get_course_server_error_raises(http, monkeypatch):
    def broken(course_id):
        raise RuntimeError("boom")

    monkeypatch.setattr(server.course_service, "get_course", broken)
    with pytest.raises(ApiError, match="500"):
        RemoteCourseService("", http=http).get_course("202")


def test_remote_get_course_encodes_special_characters(http):
    # Without encoding, "101?x" reaches the server as id "101" and returns the wrong course
    assert RemoteCourseService("", http=http).get_course("101?x") is None
