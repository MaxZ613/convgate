"""The reference answer, and the check the graders use. Every input has exactly one answer."""
from datetime import date
from fractions import Fraction


def reference(data):
    marks = {(mark["student"], mark["assignment"]): mark for mark in data["marks"]}
    return [_student(data, student, marks) for student in data["students"]]


def _points(data, assignment, mark):
    """The points of a mark, or None if the assignment is left out."""
    if mark is None:
        return Fraction(0) if assignment["due"] < data["as_of"] else None
    if mark["excused"]:
        return None
    days = (date.fromisoformat(mark["submitted"]) - date.fromisoformat(assignment["due"])).days
    deduction = max(days, 0) * Fraction(data["late_percent"] * assignment["max"], 100)
    return mark["points"] - min(deduction, Fraction(mark["points"], 2))


def _student(data, student, marks):
    rows, weighted, weights, steps = [], 0, 0, 0
    for category in data["categories"]:
        regular, bonus = [], 0
        for place, assignment in enumerate(data["assignments"]):
            if assignment["category"] != category["name"]:
                continue
            points = _points(data, assignment, marks.get((student, assignment["id"])))
            if points is None:
                continue
            if assignment["bonus"]:
                bonus += points
            else:
                regular.append((points / assignment["max"], -assignment["max"], place, points))
        regular.sort()
        number = min(category["drop"], max(len(regular) - 1, 0))
        dropped, kept = regular[:number], regular[number:]

        result = None
        if kept:
            result = (sum(row[3] for row in kept) + bonus) / sum(-row[1] for row in kept)
            result = min(result, Fraction(1))
            weighted += category["weight"] * result
            weights += category["weight"]
            if result * 100 < category["minimum"]:
                steps += 1
        rows.append({
            "name": category["name"],
            "result": _tenths(result),
            "dropped": [data["assignments"][place]["id"] for place in sorted(row[2] for row in dropped)],
        })

    total = weighted / weights if weights else None
    grade = None
    if total is not None:
        place = next(i for i, row in enumerate(data["grades"]) if row["from"] <= total * 100)
        grade = data["grades"][min(place + steps, len(data["grades"]) - 1)]["grade"]
    return {"student": student, "total": _tenths(total), "grade": grade, "categories": rows}


def _tenths(share):
    return None if share is None else (share * 2000 + 1) // 2


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    return _difference(output, reference(data), "output")


def _difference(got, want, where):
    if type(got) is not type(want):
        return f"{where}: not of type {type(want).__name__}"
    if type(want) is dict:
        if got.keys() != want.keys():
            return f"{where}: not an object with the right keys"
        pairs = [(got[key], want[key], f"{where}.{key}") for key in want]
    elif type(want) is list:
        if len(got) != len(want):
            return f"{where}: not a list of {len(want)} entries"
        pairs = [(a, b, f"{where}[{i}]") for i, (a, b) in enumerate(zip(got, want))]
    else:
        return None if got == want else f"{where} is not {want}"
    return next((reason for pair in pairs if (reason := _difference(*pair))), None)
