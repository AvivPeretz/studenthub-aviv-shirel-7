# test_sort_filter.py - STU-702: sort and filter the course list (GET /api/v1/courses)
#
# These tests go through HTTP with app.test_client(), so they check what the client sees.
# The contract is in API.md, section 4.
import pytest

import server

URL = "/api/v1/courses"


@pytest.fixture
def client():
    return server.app.test_client()


def ids(response):
    return [c["id"] for c in response.get_json()]


# ---------- 200: sort ----------
def test_sort_by_name(client):
    response = client.get(URL, query_string={"dept": "cs", "sort": "name"})
    assert response.status_code == 200
    names = [c["name"] for c in response.get_json()]
    assert names == ["Algorithms", "Data Structures", "Intro to CS"]


def test_sort_by_name_desc(client):
    response = client.get(URL, query_string={"dept": "cs", "sort": "name", "order": "desc"})
    assert response.status_code == 200
    assert ids(response) == ["101", "202", "303"]


def test_sort_by_price_desc_with_student_uses_final_price(client):
    # Noa (student 3) is excellent: 25% off. Final prices: 101=75, 202=112.5, 303=150
    response = client.get(URL, query_string={
        "dept": "cs", "student": "3", "sort": "price", "order": "desc"})
    assert response.status_code == 200
    assert [c["final_price"] for c in response.get_json()] == [150.0, 112.5, 75.0]


def test_order_asc_is_the_default(client):
    response = client.get(URL, query_string={"dept": "math", "sort": "price"})
    assert ids(response) == ["901", "902"]


# ---------- 200: price_max ----------
def test_price_max_with_student_uses_final_price(client):
    # The example from API.md: 202 costs 150, but Noa pays 112.5, so it is kept.
    response = client.get(URL, query_string={
        "dept": "cs", "student": "3", "sort": "price", "order": "desc", "price_max": "120"})
    assert response.status_code == 200
    assert response.get_json() == [
        {"id": "202", "name": "Data Structures", "prereqs": ["101"],
         "prereqs_text": "Intro to CS (101)", "price": 150.0, "final_price": 112.5},
        {"id": "101", "name": "Intro to CS", "prereqs": [],
         "prereqs_text": "None", "price": 100.0, "final_price": 75.0},
    ]


def test_price_max_without_student_uses_price(client):
    response = client.get(URL, query_string={"dept": "cs", "price_max": "150"})
    assert ids(response) == ["101", "202"]


def test_filter_with_no_results_returns_200_empty_list(client):
    response = client.get(URL, query_string={"dept": "cs", "price_max": "0"})
    assert response.status_code == 200
    assert response.get_json() == []


# ---------- 400: validation ----------
def test_two_problems_are_returned_together(client):
    response = client.get(URL, query_string={"dept": "cs", "sort": "date", "price_max": "cheap"})
    assert response.status_code == 400
    assert response.get_json() == {
        "error": "Invalid query parameters",
        "details": [
            "sort must be 'name' or 'price', got 'date'",
            "price_max must be a number, got 'cheap'",
        ],
    }


def test_negative_price_max_returns_400(client):
    response = client.get(URL, query_string={"dept": "cs", "price_max": "-5"})
    assert response.status_code == 400
    assert response.get_json()["details"] == ["price_max must be 0 or more, got '-5'"]


def test_order_without_sort_returns_400(client):
    response = client.get(URL, query_string={"dept": "cs", "order": "desc"})
    assert response.status_code == 400
    assert response.get_json()["details"] == ["order needs sort"]


def test_bad_order_returns_400(client):
    response = client.get(URL, query_string={"dept": "cs", "sort": "name", "order": "up"})
    assert response.status_code == 400
    assert response.get_json()["details"] == ["order must be 'asc' or 'desc', got 'up'"]


@pytest.mark.parametrize("value", ["nan", "inf", "-inf", "NaN"])
def test_nan_and_inf_are_not_numbers(client, value):
    response = client.get(URL, query_string={"dept": "cs", "price_max": value})
    assert response.status_code == 400
    assert response.get_json()["details"] == [f"price_max must be a number, got '{value}'"]


# ---------- order of checks (API.md, decision 9) ----------
def test_missing_dept_is_checked_first(client):
    response = client.get(URL, query_string={"sort": "date"})
    assert response.status_code == 400
    assert response.get_json() == {"error": "Missing 'dept' query parameter"}


def test_validation_comes_before_student_404(client):
    response = client.get(URL, query_string={"dept": "cs", "student": "42", "sort": "date"})
    assert response.status_code == 400


def test_validation_comes_before_department_404(client):
    response = client.get(URL, query_string={"dept": "physics", "sort": "date"})
    assert response.status_code == 400


def test_student_404_comes_before_department_404(client):
    response = client.get(URL, query_string={"dept": "physics", "student": "42", "sort": "name"})
    assert response.status_code == 404
    assert response.get_json() == {"error": "Student '42' not found"}


# ---------- no new params: same answer as before ----------
def test_no_new_params_gives_the_same_list_as_before(client):
    response = client.get(URL, query_string={"dept": "cs", "student": "1"})
    assert response.status_code == 200
    assert ids(response) == ["101", "202", "303"]
    assert [c["final_price"] for c in response.get_json()] == [90.0, 135.0, 180.0]


def test_empty_values_count_as_not_sent(client):
    # Like dept=, an empty sort / order / price_max means "not sent", so no 400
    response = client.get("/api/v1/courses?dept=cs&student=1&sort=&order=&price_max=")
    assert response.status_code == 200
    assert ids(response) == ["101", "202", "303"]


def test_unknown_params_are_ignored(client):
    response = client.get(URL, query_string={"dept": "cs", "color": "blue"})
    assert response.status_code == 200
    assert ids(response) == ["101", "202", "303"]
