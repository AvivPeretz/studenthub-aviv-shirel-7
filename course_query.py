# course_query.py - STU-702: sort and filter the course list
#
# Two pure functions, no Flask here, so they are easy to test without HTTP:
#   parse_course_query: reads sort / order / price_max from the query string and finds ALL problems
#   apply_course_query: filters by final_price and sorts a list of course dicts
# The rules come from API.md, section 4.
import math
from dataclasses import dataclass
from typing import Mapping, Optional

SORT_FIELDS = ("name", "price")
ORDERS = ("asc", "desc")


@dataclass(frozen=True)
class CourseQuery:
    sort: Optional[str] = None          # "name", "price" or None (keep the original order)
    descending: bool = False
    price_max: Optional[float] = None   # None means no filter


def parse_course_query(args: Mapping[str, str]) -> tuple[CourseQuery, list[str]]:
    """Read sort, order and price_max. Return the query and a list of all problems found.
    If the list is not empty, the query should not be used.
    An empty value (for example sort=) counts as not sent, the same as an empty dept."""
    errors = []

    sort = _get(args, "sort")
    if sort is not None and sort not in SORT_FIELDS:
        errors.append(f"sort must be 'name' or 'price', got '{sort}'")

    order = _get(args, "order")
    if order is not None:
        if order not in ORDERS:
            errors.append(f"order must be 'asc' or 'desc', got '{order}'")
        if sort is None:
            errors.append("order needs sort")

    price_max = None
    raw_price_max = _get(args, "price_max")
    if raw_price_max is not None:
        price_max = _parse_number(raw_price_max)
        if price_max is None:
            errors.append(f"price_max must be a number, got '{raw_price_max}'")
        elif price_max < 0:
            errors.append(f"price_max must be 0 or more, got '{raw_price_max}'")

    query = CourseQuery(sort=sort, descending=(order == "desc"), price_max=price_max)
    return query, errors


def apply_course_query(courses: list[dict], query: CourseQuery) -> list[dict]:
    """Filter by final_price and sort. Returns a new list. The sort is stable:
    courses with the same value keep their original order (also with descending)."""
    result = list(courses)
    if query.price_max is not None:
        result = [c for c in result if c["final_price"] <= query.price_max]
    if query.sort == "name":
        result.sort(key=lambda c: c["name"], reverse=query.descending)
    elif query.sort == "price":
        result.sort(key=lambda c: c["final_price"], reverse=query.descending)
    return result


def _get(args: Mapping[str, str], name: str) -> Optional[str]:
    """The value of a param, or None if it was not sent or is empty."""
    value = args.get(name)
    return value if value else None


def _parse_number(text: str) -> Optional[float]:
    """A finite number, or None. nan and inf are not valid numbers."""
    try:
        value = float(text)
    except ValueError:
        return None
    return value if math.isfinite(value) else None
