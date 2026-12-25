"""The edge grader's inputs: the edges spec.md names, written from the spec alone.

Edges:
- no assignments; no marks; one student; one grade
- a category without assignments, and one with only bonus assignments
- missing work due the day before `as_of`, on `as_of`, and after it
- work handed in for an assignment that is not due yet
- work submitted on the due date, and one day late
- a late deduction of exactly half the points, and one that would be more; `late_percent` 0 and 100
- late bonus work
- an excused assignment, also one with late or low work; a student excused from all regular work of a category
- marks with equal shares and different `max` where some are dropped, and with equal `max` too
- exactly `drop` regular marks, one more, and fewer; `drop` 0
- a missing mark that is dropped; a bonus mark lower than the dropped ones
- a result above 100 percent because of bonus work
- a result and a total that end in half a tenth
- a total equal to a grade's `from`, and one just below it that is rounded up to it
- a result equal to the category's `minimum`, and one just below it that is rounded up to it
- two categories below their minimum; the last grade reached before all steps are taken
- a student without a total next to a category that has a weight
"""
from datetime import date, timedelta

STUDENTS = ["mia", "ben", "zoe", "ana", "leo"]
NAMES = ["labs", "essays", "exams", "quizzes"]


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    as_of = date(2024, 1, 1) + timedelta(days=rng.choice([0, 59, 60, rng.randint(0, 700)]))
    share = rng.choice([50, 60, 75, 80, 90])  # percent; many students reach just this everywhere
    late_percent = rng.choice([0, 5, 10, 10, 20, 50, 100])
    big = rng.random() < 0.18  # one long category, in which a point is less than half a tenth
    many = 1 if big else rng.randint(1, 4)
    weights = rng.choice([[100, 1, 100, 50], [100, 1, 100, 50], [30, 30, 30, 30], [20, 50, 1, 7]])
    categories, assignments = [], []
    for name, weight in zip(rng.sample(NAMES, many), weights):
        drop = 0 if big else rng.choice([0, 1, 1, 2, 3])
        minimum = share if big else rng.choice([0, share, share, share + 1, 100])
        categories.append({"name": name, "weight": weight, "drop": drop, "minimum": minimum})
        regular = rng.randint(22, 28) if big else max(0, drop + rng.choice([-1, 0, 1, 1, 2]))
        bonus = rng.choice([0, 0, 1, 2])
        maxes = [100] if big else rng.choice([[20, 40, 60, 80, 100], [20, 40], [80], [16, 80]])
        for number in range(regular + bonus):
            days = rng.choice([30, 12, 5, 1]) if big else rng.choice([30, 12, 3, 1, 1, 0, -1, -9])
            due = as_of - timedelta(days=days)
            assignments.append({
                "category": name, "max": rng.choice(maxes), "due": due.isoformat(), "bonus": number >= regular,
            })
    if rng.random() < 0.04:
        assignments = []
    rng.shuffle(assignments)
    assignments = [{"id": f"w{number}"} | work for number, work in enumerate(assignments, 1)]

    students = rng.sample(STUDENTS, rng.randint(1, 5))
    marks = []
    for student in students:
        marks += _marks(rng, student, assignments, categories, as_of, share, late_percent)
    if rng.random() < 0.06:
        marks = []
    rng.shuffle(marks)
    return {
        "as_of": as_of.isoformat(), "late_percent": late_percent, "categories": categories,
        "assignments": assignments, "grades": _grades(rng, share), "students": students, "marks": marks,
    }


def _grades(rng, share):
    limits = {share, share - 10, 0} | set(rng.sample([share + 1, share + 5, 95, 40, 1], 2))
    if rng.random() < 0.08:
        limits = {0}
    return [{"grade": grade, "from": limit} for grade, limit in zip("ABCDEF", sorted(limits, reverse=True))]


def _marks(rng, student, assignments, categories, as_of, share, late_percent):
    """One student's marks. The kind of student says which edge they are for."""
    kind = rng.choice(["even", "short", "short", "late", "late", "gaps", "bonus", "mixed", "mixed"])
    marks = []
    for work in assignments:
        full, due = work["max"], date.fromisoformat(work["due"])
        points, submitted, excused = full * share // 100, due - timedelta(days=rng.choice([0, 0, 2])), False
        if kind == "gaps":
            if rng.random() < 0.4:
                continue
            excused = rng.random() < 0.5
        elif kind == "bonus":
            points = full if work["bonus"] or rng.random() < 0.7 else full - 1
        elif kind == "mixed":
            points = rng.choice([0, 1, full // 2, points, points, full - 1, full, rng.randint(0, full)])
            excused = rng.random() < 0.1
            if rng.random() < 0.1:
                continue
        if kind == "late" or kind == "mixed" and rng.random() < 0.3:
            days = rng.choice([1, 1, 2, 5])
            submitted = due + timedelta(days=days)
            twice = 2 * days * late_percent * full // 100  # half of this is the whole deduction
            if twice <= full:
                points = min(full, max(0, twice + rng.choice([0, 0, -1, 1, full // 4])))
        marks.append({
            "student": student, "assignment": work["id"], "points": points,
            "submitted": min(submitted, as_of).isoformat(), "excused": excused,
        })
    if kind == "short":  # one point below the even share, if possible where it weighs least
        light = min(categories, key=lambda category: category["weight"])["name"]
        regular = {work["id"]: work["category"] for work in assignments if not work["bonus"]}
        mine = [mark for mark in marks if mark["assignment"] in regular and mark["points"]]
        mine = [mark for mark in mine if regular[mark["assignment"]] == light] or mine
        if mine:
            rng.choice(mine)["points"] -= 1
    if kind != "mixed" and rng.random() < 0.15:  # excused from a whole category
        name = rng.choice(categories)["name"]
        ids = {work["id"] for work in assignments if work["category"] == name and not work["bonus"]}
        for mark in marks:
            mark["excused"] = mark["excused"] or mark["assignment"] in ids
    return marks
