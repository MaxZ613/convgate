"""Wrong: category results are rounded to tenths before they go into the total and are compared with `minimum`."""

from datetime import date
from fractions import Fraction
from math import floor


def earned(mark, assignment, late_percent):
    late = (date.fromisoformat(mark["submitted"]) - date.fromisoformat(assignment["due"])).days
    points = Fraction(mark["points"])
    if late > 0:
        points -= min(Fraction(late * late_percent * assignment["max"], 100), points / 2)
    return points


def nearest(value):
    return floor(value + Fraction(1, 2))


def solve(data):
    marks = {(m["student"], m["assignment"]): m for m in data["marks"]}

    def points_of(student, assignment):
        """The points after any deduction, or None if the assignment is left out for the student."""
        mark = marks.get((student, assignment["id"]))
        if mark is None:
            return Fraction(0) if assignment["due"] < data["as_of"] else None
        return None if mark["excused"] else earned(mark, assignment, data["late_percent"])

    def category_result(student, category):
        regular, bonus = [], Fraction(0)
        for place, assignment in enumerate(data["assignments"]):
            if assignment["category"] != category["name"]:
                continue
            points = points_of(student, assignment)
            if points is None:
                continue
            if assignment["bonus"]:
                bonus += points
            else:
                regular.append((points / assignment["max"], -assignment["max"], place, points))
        if not regular:
            return None, []
        regular.sort()
        cut = min(category["drop"], len(regular) - 1)
        dropped = sorted(place for _, _, place, _ in regular[:cut])
        kept = regular[cut:]
        share = (sum(k[3] for k in kept) + bonus) / sum(-k[1] for k in kept)
        return nearest(min(share, Fraction(1)) * 1000), [data["assignments"][place]["id"] for place in dropped]

    report = []
    for student in data["students"]:
        results = [category_result(student, c) for c in data["categories"]]
        counted = [(c, result) for c, (result, _) in zip(data["categories"], results) if result is not None]
        total = grade = None
        if counted:
            total = Fraction(sum(c["weight"] * result for c, result in counted), sum(c["weight"] for c, _ in counted))
            step = next(i for i, g in enumerate(data["grades"]) if g["from"] * 10 <= total)
            step += sum(result < c["minimum"] * 10 for c, result in counted)
            grade = data["grades"][min(step, len(data["grades"]) - 1)]["grade"]
        report.append(
            {
                "student": student,
                "total": None if total is None else nearest(total),
                "grade": grade,
                "categories": [
                    {"name": c["name"], "result": result, "dropped": dropped}
                    for c, (result, dropped) in zip(data["categories"], results)
                ],
            }
        )
    return report
