"""Turn all marks into records first, file them by student and category, and take the lowest with heapq."""

import heapq
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from fractions import Fraction


@dataclass(frozen=True)
class Mark:
    place: int
    id: str
    out_of: int
    points: Fraction

    def drop_key(self):
        return (self.points / self.out_of, -self.out_of, self.place)


def after_deduction(points, out_of, due, submitted, late_percent):
    overdue = date.fromisoformat(submitted).toordinal() - date.fromisoformat(due).toordinal()
    if overdue <= 0:
        return Fraction(points)
    return max(Fraction(points, 2), points - Fraction(out_of * late_percent, 100) * overdue)


def file_marks(data):
    handed_in = defaultdict(dict)
    for m in data["marks"]:
        handed_in[m["assignment"]][m["student"]] = m
    regular, bonus = defaultdict(list), defaultdict(Fraction)
    for place, a in enumerate(data["assignments"]):
        for student in data["students"]:
            missing = {"points": 0, "submitted": a["due"], "excused": a["due"] >= data["as_of"]}
            m = handed_in[a["id"]].get(student, missing)
            if m["excused"]:
                continue
            points = after_deduction(m["points"], a["max"], a["due"], m["submitted"], data["late_percent"])
            if a["bonus"]:
                bonus[student, a["category"]] += points
            else:
                regular[student, a["category"]].append(Mark(place, a["id"], a["max"], points))
    return regular, bonus


def rounded(percent):
    if percent is None:
        return None
    whole, rest = divmod(percent * 10, 1)
    return whole + (rest >= Fraction(1, 2))


def solve(data):
    regular, bonus = file_marks(data)
    names = [g["grade"] for g in data["grades"]]
    output = []
    for student in data["students"]:
        categories = []
        weighted, weight, steps = Fraction(0), 0, 0
        for c in data["categories"]:
            marks = regular[student, c["name"]]
            dropped, percent = [], None
            if marks:
                dropped = heapq.nsmallest(min(c["drop"], len(marks) - 1), marks, key=Mark.drop_key)
                left = [m for m in marks if m not in dropped]
                points = sum(m.points for m in left) + bonus[student, c["name"]]
                percent = min(Fraction(100), 100 * points / sum(m.out_of for m in left))
                weighted += percent * c["weight"]
                weight += c["weight"]
                if percent < c["minimum"]:
                    steps += 1
            ids = [m.id for m in marks if m in dropped]
            categories.append({"name": c["name"], "result": rounded(percent), "dropped": ids})

        total = weighted / weight if weight else None
        grade = None
        if total is not None:
            unreached = sum(g["from"] > total for g in data["grades"])
            grade = names[unreached:][:steps + 1][-1]
        output.append({"student": student, "total": rounded(total), "grade": grade, "categories": categories})
    return output
