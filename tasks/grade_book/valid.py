"""Why spec.md does not allow an input, written from the spec alone."""
import re
from datetime import date

TOP = {"as_of", "late_percent", "categories", "assignments", "grades", "students", "marks"}


def problem(data):
    """The first broken promise as text, or None if the input is allowed."""
    if not isinstance(data, dict) or set(data) != TOP:
        return "the input needs exactly the keys " + ", ".join(sorted(TOP))
    if not _is_date(data["as_of"]):
        return "as_of must be a real date in 2000 to 2099"
    if not _whole(data["late_percent"], 0, 100):
        return "late_percent must be a whole number from 0 to 100"
    for key, low, high in (("categories", 1, 6), ("assignments", 0, 40), ("grades", 1, 10), ("students", 1, 30)):
        if not isinstance(data[key], list) or not low <= len(data[key]) <= high:
            return f"{key} must be a list of {low} to {high}"
    if not isinstance(data["marks"], list):
        return "marks must be a list"

    for category in data["categories"]:
        if not isinstance(category, dict) or set(category) != {"name", "weight", "drop", "minimum"}:
            return "a category needs exactly the keys name, weight, drop and minimum"
        if not _whole(category["weight"], 1, 100) or not _whole(category["drop"], 0, 10):
            return "weight must be from 1 to 100 and drop from 0 to 10"
        if not _whole(category["minimum"], 0, 100):
            return "minimum must be from 0 to 100"
    categories = [category["name"] for category in data["categories"]]

    for assignment in data["assignments"]:
        if not isinstance(assignment, dict) or set(assignment) != {"id", "category", "max", "due", "bonus"}:
            return "an assignment needs exactly the keys id, category, max, due and bonus"
        if assignment["category"] not in categories:
            return "an assignment's category is not listed"
        if not _whole(assignment["max"], 1, 100):
            return "max must be from 1 to 100"
        if not _is_date(assignment["due"]):
            return "due must be a real date in 2000 to 2099"
        if not isinstance(assignment["bonus"], bool):
            return "bonus must be true or false"
    ids = [assignment["id"] for assignment in data["assignments"]]

    for grade in data["grades"]:
        if not isinstance(grade, dict) or set(grade) != {"grade", "from"} or not _whole(grade["from"], 0, 100):
            return "a grade needs exactly the keys grade and from, with from 0 to 100"
    limits = [grade["from"] for grade in data["grades"]]
    if limits[-1] != 0 or any(low >= high for high, low in zip(limits, limits[1:])):
        return "grades must have falling `from`, the last one 0"

    letters = [grade["grade"] for grade in data["grades"]]
    lists = (("category", categories), ("assignment", ids), ("grade", letters), ("student", data["students"]))
    for what, names in lists:
        if not all(isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9]{1,12}", name) for name in names):
            return f"a {what} must be called by 1 to 12 letters or digits"
        if len(set(names)) != len(names):
            return f"a {what} is listed twice"

    points = {assignment["id"]: assignment["max"] for assignment in data["assignments"]}
    seen = set()
    for mark in data["marks"]:
        if not isinstance(mark, dict) or set(mark) != {"student", "assignment", "points", "submitted", "excused"}:
            return "a mark needs exactly the keys student, assignment, points, submitted and excused"
        if mark["student"] not in data["students"] or mark["assignment"] not in ids:
            return "a mark's student or assignment is not listed"
        if (mark["student"], mark["assignment"]) in seen:
            return "a student has two marks for one assignment"
        seen.add((mark["student"], mark["assignment"]))
        if not _whole(mark["points"], 0, points[mark["assignment"]]):
            return "points must be from 0 to max"
        if not _is_date(mark["submitted"]) or mark["submitted"] > data["as_of"]:
            return "submitted must be a real date in 2000 to 2099, not after as_of"
        if not isinstance(mark["excused"], bool):
            return "excused must be true or false"
    return None


def _is_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"20[0-9]{2}-[0-9]{2}-[0-9]{2}", value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _whole(value, low, high):
    return type(value) is int and low <= value <= high
