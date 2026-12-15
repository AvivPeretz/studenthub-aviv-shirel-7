# test_course_query.py - STU-702: unit tests for course_query.py, without HTTP
import pytest

from course_query import CourseQuery, apply_course_query, parse_course_query


# ---------- parse_course_query ----------
def test_no_params_gives_empty_query_and_no_errors():
    query, errors = parse_course_query({})
    assert query == CourseQuery()
    assert errors == []


def test_valid_params_are_parsed():
    query, errors = parse_course_query({"sort": "price", "order": "desc", "price_max": "120"})
    assert errors == []
    assert query == CourseQuery(sort="price", descending=True, price_max=120.0)


def test_order_defaults_to_asc():
    query, errors = parse_course_query({"sort": "name"})
    assert errors == []
    assert query.descending is False


def test_price_max_zero_is_valid():
    query, errors = parse_course_query({"price_max": "0"})
    assert errors == []
    assert query.price_max == 0.0


def test_other_params_are_ignored():
    query, errors = parse_course_query({"dept": "cs", "student": "1", "color": "blue"})
    assert errors == []
    assert query == CourseQuery()


def test_all_problems_are_returned_in_order():
    _, errors = parse_course_query({"sort": "date", "order": "up", "price_max": "cheap"})
    assert errors == [
        "sort must be 'name' or 'price', got 'date'",
        "order must be 'asc' or 'desc', got 'up'",
        "price_max must be a number, got 'cheap'",
    ]


def test_order_without_sort():
    _, errors = parse_course_query({"order": "asc"})
    assert errors == ["order needs sort"]


def test_bad_order_without_sort_gives_both_problems():
    _, errors = parse_course_query({"order": "up"})
    assert errors == ["order must be 'asc' or 'desc', got 'up'", "order needs sort"]


@pytest.mark.parametrize("value", ["nan", "inf", "-inf", "Infinity", "12abc"])
def test_price_max_not_a_number(value):
    _, errors = parse_course_query({"price_max": value})
    assert errors == [f"price_max must be a number, got '{value}'"]


def test_empty_values_count_as_not_sent():
    # Same as dept: an empty value means the param was not sent (Aviv's review)
    query, errors = parse_course_query({"sort": "", "order": "", "price_max": ""})
    assert errors == []
    assert query == CourseQuery()


def test_empty_order_with_sort_uses_asc():
    query, errors = parse_course_query({"sort": "price", "order": ""})
    assert errors == []
    assert query == CourseQuery(sort="price", descending=False)


def test_price_max_negative():
    _, errors = parse_course_query({"price_max": "-0.5"})
    assert errors == ["price_max must be 0 or more, got '-0.5'"]


# ---------- apply_course_query ----------
COURSES = [
    {"id": "1", "name": "Charlie", "final_price": 50.0},
    {"id": "2", "name": "Alpha", "final_price": 80.0},
    {"id": "3", "name": "Bravo", "final_price": 50.0},
]


def ids(courses):
    return [c["id"] for c in courses]


def test_empty_query_keeps_the_original_order():
    assert ids(apply_course_query(COURSES, CourseQuery())) == ["1", "2", "3"]


def test_sort_by_name():
    assert ids(apply_course_query(COURSES, CourseQuery(sort="name"))) == ["2", "3", "1"]


def test_sort_by_price_is_stable():
    # 1 and 3 have the same price, so they keep their original order
    assert ids(apply_course_query(COURSES, CourseQuery(sort="price"))) == ["1", "3", "2"]


def test_sort_by_price_desc_is_stable():
    result = apply_course_query(COURSES, CourseQuery(sort="price", descending=True))
    assert ids(result) == ["2", "1", "3"]


def test_price_max_keeps_courses_up_to_the_limit():
    assert ids(apply_course_query(COURSES, CourseQuery(price_max=50.0))) == ["1", "3"]


def test_price_max_can_leave_nothing():
    assert apply_course_query(COURSES, CourseQuery(price_max=10.0)) == []


def test_input_list_is_not_changed():
    original = list(COURSES)
    apply_course_query(COURSES, CourseQuery(sort="name", price_max=60.0))
    assert COURSES == original
