"""A second reference and check, written from spec.md alone. Shares no code or method with check.py.

Whole numbers only: points are counted in two-hundredths, and shares are compared by multiplying crosswise. A mark is dropped
if few enough marks come before it, without sorting.
"""
import json
from datetime import date
from math import prod

UNIT = 200  # one point: a deduction is a whole number of hundredths, half of the points a whole number of halves


def _day(text):
    return date.fromisoformat(text).toordinal()


def _marks(data, student, category):
    """[(assignment, its place, points in units)] for the marks that count, bonus ones included."""
    entries = {mark["assignment"]: mark for mark in data["marks"] if mark["student"] == student}
    found = []
    for place, assignment in enumerate(data["assignments"]):
        entry = entries.get(assignment["id"])
        if assignment["category"] != category or (entry and entry["excused"]):
            continue
        if entry:
            late = max(_day(entry["submitted"]) - _day(assignment["due"]), 0)
            full = entry["points"] * UNIT
            found.append((assignment, place, max(full - late * data["late_percent"] * assignment["max"] * 2, full // 2)))
        elif _day(assignment["due"]) < _day(data["as_of"]):
            found.append((assignment, place, 0))
    return found


def _goes_first(a, b):
    """Is mark `a` dropped before mark `b`?"""
    left, right = a[2] * b[0]["max"], b[2] * a[0]["max"]
    if left != right:
        return left < right
    if a[0]["max"] != b[0]["max"]:
        return a[0]["max"] > b[0]["max"]
    return a[1] < b[1]


def _category(data, student, category):
    """(numerator, denominator) or None, and the dropped ids."""
    marks = _marks(data, student, category["name"])
    regular = [mark for mark in marks if not mark[0]["bonus"]]
    if not regular:
        return None, []
    order = {mark[1]: sum(_goes_first(other, mark) for other in regular) for mark in regular}
    out = {place for place, before in order.items() if before < category["drop"] and before < len(regular) - 1}
    top = sum(points for _, place, points in marks if place not in out)
    bottom = UNIT * sum(assignment["max"] for assignment, place, _ in regular if place not in out)
    return (min(top, bottom), bottom), [mark[0]["id"] for mark in regular if mark[1] in out]


def _rounded(pair):
    """In tenths of a percent, an exact half up."""
    if pair is None:
        return None
    whole, rest = divmod(pair[0] * 1000, pair[1])
    return whole + (2 * rest >= pair[1])


def reference(data):
    output = []
    for student in data["students"]:
        results = [_category(data, student, category) for category in data["categories"]]
        present = [(pair, category) for (pair, _), category in zip(results, data["categories"]) if pair]
        total = grade = None
        if present:
            common = prod(pair[1] for pair, _ in present)
            total = (sum(category["weight"] * pair[0] * (common // pair[1]) for pair, category in present),
                     common * sum(category["weight"] for _, category in present))
            too_high = sum(row["from"] * total[1] > 100 * total[0] for row in data["grades"])
            below = sum(100 * pair[0] < category["minimum"] * pair[1] for pair, category in present)
            grade = [row["grade"] for row in data["grades"]][too_high:][:below + 1][-1]
        output.append({
            "student": student, "total": _rounded(total), "grade": grade,
            "categories": [
                {"name": category["name"], "result": _rounded(pair), "dropped": dropped}
                for (pair, dropped), category in zip(results, data["categories"])
            ],
        })
    return output


def check(data, output):
    """Why `output` is wrong, or None. As JSON text, 1, 1.0 and true all differ."""
    try:
        same = json.dumps(output, sort_keys=True) == json.dumps(reference(data), sort_keys=True)
    except (TypeError, ValueError, RecursionError):
        same = False
    return None if same else "not the expected answer"
