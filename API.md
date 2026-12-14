# StudentHub API Contract (Exercise 7)

This file is the contract for STU-701 and STU-702.
We both code against it. Any change needs agreement from both of us and its own commit that says why.

Base URL: `http://127.0.0.1:5000/api/v1`

## 1. Error format (whole server)

Every error is JSON, never HTML. The status code always matches what happened (never 200 with an error in the body).

Single error:

```json
{"error": "Course '999' not found"}
```

Validation error (400) with all problems found, not only the first one:

```json
{"error": "Invalid query parameters", "details": ["...", "..."]}
```

- `error` (string) is always there.
- `details` (list of strings) is there only for 400 validation errors on the course list.
- Existing endpoints keep their current error messages and extra fields (for example `result` on the cart endpoint).

## 2. STU-701: Get one course

### `GET /api/v1/courses/<course_id>`

| Parameter | Where | Required | Valid values |
|---|---|---|---|
| `course_id` | path | yes | a course id, for example `202` |
| `student` | query | no | an existing student id. Gives the personal price (same pricing policy as the course list) |

Success:

```
GET /api/v1/courses/202?student=3
200 {"id": "202", "name": "Data Structures", "dept": "cs", "prereqs_text": "Intro to CS (101)", "price": 150.0, "final_price": 112.5}
```

Without `student`, `final_price` equals `price`:

```
GET /api/v1/courses/202
200 {"id": "202", "name": "Data Structures", "dept": "cs", "prereqs_text": "Intro to CS (101)", "price": 150.0, "final_price": 150.0}
```

| Status | When | Body |
|---|---|---|
| 200 | course found (and student found, if sent) | course JSON as above |
| 404 | course does not exist | `{"error": "Course '<id>' not found"}` |
| 404 | `student` sent but does not exist | `{"error": "Student '<id>' not found"}` |
| 405 | method not supported, for example `POST` | `{"error": "Method POST not allowed"}` |
| 500 | unexpected bug in the server | `{"error": "Internal server error"}` |

Order of checks: the course is checked first, then the student.

## 3. STU-701: Server-wide errors

| Status | When | Body |
|---|---|---|
| 404 | URL that does not exist, for example `/api/v1/nope` | `{"error": "Not found: /api/v1/nope"}` |
| 405 | method not supported on an existing URL | `{"error": "Method <METHOD> not allowed"}` |
| 500 | any unhandled exception | `{"error": "Internal server error"}` |

A 500 never shows internal details to the client: no exception message and no traceback.

## 4. STU-702: Sort and filter the course list

### `GET /api/v1/courses`

| Parameter | Required | Valid values | Default |
|---|---|---|---|
| `dept` | yes | an existing department | none (missing gives 400, like today) |
| `student` | no | an existing student id | no personal price |
| `sort` | no | `name` or `price` | no sorting (same order as today) |
| `order` | no | `asc` or `desc`. Allowed only together with `sort` | `asc` |
| `price_max` | no | a number, 0 or more. Not negative, not `nan`, not `inf` | no filter |

Example:

```
GET /api/v1/courses?dept=cs&student=3&sort=price&order=desc&price_max=120
200 [
  {"id": "202", "name": "Data Structures", "prereqs": ["101"], "prereqs_text": "Intro to CS (101)", "price": 150.0, "final_price": 112.5},
  {"id": "101", "name": "Intro to CS", "prereqs": [], "prereqs_text": "None", "price": 100.0, "final_price": 75.0}
]
```

Each item has the same fields as today.

### Our decisions

1. **`price_max` uses `final_price`**, the price this student really pays. Without `student`, `final_price` equals `price`. Reason: the story is about the student's budget.
2. **`sort=price` also uses `final_price`**, for the same reason.
3. **`order` without `sort` gives 400**. Reason: it has no meaning alone, and an error is clearer than silently ignoring it.
4. **A filter with no results gives `200 []`**. Reason: the request was valid and the department exists. The list is just empty (same idea as an empty department).
5. **`price_max=0` is valid** (it returns only free courses, usually none).
6. **No parameters gives exactly the same answer as today.** The 71 existing tests keep passing and are not changed.
7. Unknown query parameters are ignored, like today.
8. Sorting is stable: courses with the same price keep their original order.
9. Order of checks: missing `dept` gives 400 first (existing message). Then `sort`, `order` and `price_max` are validated together and all problems are returned in one 400. Then student 404, then department 404.
10. **An empty value counts as not sent.** `sort=`, `order=` and `price_max=` are treated as if they were not in the URL, the same as an empty `dept` is treated as missing. Reason: a client with an empty dropdown should not get a 400.

| Status | When | Body |
|---|---|---|
| 200 | valid request (also when the filter leaves nothing: `[]`) | list of courses |
| 400 | `dept` missing | `{"error": "Missing 'dept' query parameter"}` |
| 400 | one or more invalid values in `sort`, `order`, `price_max` | `{"error": "Invalid query parameters", "details": [...]}` |
| 404 | student does not exist | `{"error": "Student '<id>' not found"}` |
| 404 | department does not exist | `{"error": "Department '<dept>' not found"}` |

Validation messages in `details`:

| Problem | Message |
|---|---|
| bad `sort` | `sort must be 'name' or 'price', got '<value>'` |
| bad `order` | `order must be 'asc' or 'desc', got '<value>'` |
| `order` without `sort` | `order needs sort` |
| `price_max` not a number (also `nan`, `inf`) | `price_max must be a number, got '<value>'` |
| `price_max` negative | `price_max must be 0 or more, got '<value>'` |

Example with two problems:

```
GET /api/v1/courses?dept=cs&sort=date&price_max=cheap
400 {"error": "Invalid query parameters", "details": ["sort must be 'name' or 'price', got 'date'", "price_max must be a number, got 'cheap'"]}
```

## 5. Endpoints that do not change

| Method and path | Statuses |
|---|---|
| `GET /api/v1/departments` | 200 |
| `GET /api/v1/students` | 200 |
| `GET /api/v1/students/<id>/cart` | 200, 404 |
| `POST /api/v1/students/<id>/cart/items` with `{"course_id": "101"}` | 201, 409, 404, 400 |
