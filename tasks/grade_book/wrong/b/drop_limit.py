"""Wrong: all regular marks of a category are dropped if there are no more than `drop`, which leaves it without a result."""

from datetime import date
from fractions import Fraction
from math import floor


def earned(mark, assignment, late_percent):
    late = (date.fromisoformat(mark["submitted"]) - date.fromisoformat(assignment["due"])).days
    points = Fraction(mark["points"])
    if late > 0:
        points -= min(Fraction(late * late_percent * assignment["max"], 100), points / 2)
    return points


def tenths(share):
    return None if share is None else floor(share * 1000 + Fraction(1, 2))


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
        regular.sort()
        places = sorted(place for _, _, place, _ in regular[:category["drop"]])
        dropped = [data["assignments"][place]["id"] for place in places]
        kept = regular[category["drop"]:]
        if not kept:
            return None, dropped
        share = (sum(k[3] for k in kept) + bonus) / sum(-k[1] for k in kept)
        return min(share, Fraction(1)), dropped

    report = []
    for student in data["students"]:
        results = [category_result(student, c) for c in data["categories"]]
        counted = [(c, share) for c, (share, _) in zip(data["categories"], results) if share is not None]
        total = grade = None
        if counted:
            total = sum(c["weight"] * share for c, share in counted) / sum(c["weight"] for c, _ in counted)
            step = next(i for i, g in enumerate(data["grades"]) if g["from"] <= total * 100)
            step += sum(share * 100 < c["minimum"] for c, share in counted)
            grade = data["grades"][min(step, len(data["grades"]) - 1)]["grade"]
        report.append(
            {
                "student": student,
                "total": tenths(total),
                "grade": grade,
                "categories": [
                    {"name": c["name"], "result": tenths(share), "dropped": dropped}
                    for c, (share, dropped) in zip(data["categories"], results)
                ],
            }
        )
    return report
