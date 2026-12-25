"""Wrong: the `max` of bonus assignments is added to the sum of `max` too."""
from datetime import date
from fractions import Fraction


def solve(data):
    given = {}
    for mark in data["marks"]:
        given.setdefault(mark["student"], {})[mark["assignment"]] = mark
    as_of = date.fromisoformat(data["as_of"])

    def score(assignment, mark):
        due = date.fromisoformat(assignment["due"])
        if mark is None:
            return 0 if due < as_of else None
        if mark["excused"]:
            return None
        late = (date.fromisoformat(mark["submitted"]) - due).days
        points = Fraction(mark["points"])
        if late > 0:
            points = max(points / 2, points - Fraction(late * data["late_percent"] * assignment["max"], 100))
        return points

    def tenths(value):
        """`value` is in percent."""
        if value is None:
            return None
        doubled = value * 20
        return (doubled.numerator // doubled.denominator + 1) // 2

    report = []
    for student in data["students"]:
        mine = given.get(student, {})
        lines, total, weight, lowered = [], Fraction(0), 0, 0
        for category in data["categories"]:
            regular, extra, extra_top = {}, Fraction(0), 0
            for assignment in data["assignments"]:
                if assignment["category"] == category["name"]:
                    points = score(assignment, mine.get(assignment["id"]))
                    if points is not None and assignment["bonus"]:
                        extra += points
                        extra_top += assignment["max"]
                    elif points is not None:
                        regular[assignment["id"]] = (Fraction(points), assignment["max"])
            before = list(regular)
            for _ in range(category["drop"]):
                if len(regular) > 1:
                    # min takes the first of equals, and a dict keeps the order of the assignments
                    del regular[min(regular, key=lambda name: (regular[name][0] / regular[name][1], -regular[name][1]))]
            percent = None
            if regular:
                earned = sum(points for points, _ in regular.values()) + extra
                top = sum(top for _, top in regular.values()) + extra_top
                percent = min(Fraction(100), 100 * earned / top)
                total += percent * category["weight"]
                weight += category["weight"]
                lowered += percent < category["minimum"]
            lines.append({"name": category["name"], "result": tenths(percent),
                          "dropped": [name for name in before if name not in regular]})
        total = total / weight if weight else None
        grade = None
        if total is not None:
            reached = [row["grade"] for row in data["grades"] if row["from"] <= total]
            grade = (reached[lowered:] or reached[-1:])[0]
        report.append({"student": student, "total": tenths(total), "grade": grade, "categories": lines})
    return report
