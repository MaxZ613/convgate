"""Integers only: points in hundredths, shares compared by cross-multiplying, results as numerator and denominator."""

from datetime import datetime
from functools import cmp_to_key


def compare(a, b):
    """Negative if mark a is dropped before mark b. A mark is (hundredths, max, place)."""
    return a[0] * b[1] - b[0] * a[1] or b[1] - a[1] or a[2] - b[2]


def half_up(numerator, denominator):
    return (2 * numerator + denominator) // (2 * denominator)


def days_late(submitted, due):
    return max(0, (datetime.strptime(submitted, "%Y-%m-%d") - datetime.strptime(due, "%Y-%m-%d")).days)


def hundredths(mark, assignment, late_percent):
    deduction = late_percent * assignment["max"] * days_late(mark["submitted"], assignment["due"])
    return 100 * mark["points"] - min(deduction, 50 * mark["points"])


def solve(data):
    grades = data["grades"]
    output = []
    for student in data["students"]:
        entries = {m["assignment"]: m for m in data["marks"] if m["student"] == student}
        regular = {c["name"]: [] for c in data["categories"]}
        extra = {c["name"]: 0 for c in data["categories"]}
        for place, a in enumerate(data["assignments"]):
            if a["id"] in entries:
                if entries[a["id"]]["excused"]:
                    continue
                value = hundredths(entries[a["id"]], a, data["late_percent"])
            elif a["due"] < data["as_of"]:
                value = 0
            else:
                continue
            if a["bonus"]:
                extra[a["category"]] += value
            else:
                regular[a["category"]].append((value, a["max"], place))

        rows = []
        numerator, denominator, weights = 0, 1, 0  # total = numerator / (denominator * weights)
        lowered = 0
        for c in data["categories"]:
            marks = sorted(regular[c["name"]], key=cmp_to_key(compare))
            row = {"name": c["name"], "result": None, "dropped": []}
            rows.append(row)
            if not marks:
                continue
            split = min(c["drop"], len(marks) - 1)
            gone = {place for _, _, place in marks[:split]}
            row["dropped"] = [a["id"] for i, a in enumerate(data["assignments"]) if i in gone]
            below = 100 * sum(m[1] for m in marks[split:])
            above = min(below, extra[c["name"]] + sum(m[0] for m in marks[split:]))
            row["result"] = half_up(1000 * above, below)
            lowered += 100 * above < c["minimum"] * below
            numerator = numerator * below + c["weight"] * above * denominator
            denominator *= below
            weights += c["weight"]

        entry = {"student": student, "total": None, "grade": None, "categories": rows}
        if weights:
            whole = denominator * weights
            entry["total"] = half_up(1000 * numerator, whole)
            reached = [i for i, g in enumerate(grades) if g["from"] * whole <= 100 * numerator]
            entry["grade"] = grades[min(reached[0] + lowered, len(grades) - 1)]["grade"]
        output.append(entry)
    return output
