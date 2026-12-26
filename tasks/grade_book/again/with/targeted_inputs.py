"""Inputs aimed at the rules of spec.md: limits, ties, exact halves, day borders, and work that is left out."""
from datetime import date, timedelta

DAYS = ("2024-03-01", "2023-03-02", "2024-01-01", "2025-01-03", "2024-12-31", "2023-10-31", "2028-02-29", "2024-05-06")
CATEGORIES = ("quizzes", "labs", "exams", "homework", "project", "essays")
STUDENTS = ("eva", "ben", "finn", "ana", "dan", "cleo", "ida", "gus", "hal", "kim", "joe", "lea", "max", "ned")
GRADES = ("A", "Aminus", "Bplus", "B", "Cplus", "C", "Dplus", "D", "E", "F")
# Sums of `max` for which a point is an odd number of half tenths.
HALVES = ((80,), (16,), (40, 40), (30, 50), (20, 60), (32, 48), (10, 30, 40), (8, 8))


def generate(rng):
    """One input. `rng` is a random.Random."""
    as_of = date.fromisoformat(rng.choice(DAYS))
    late = rng.choice((5, 10, 10, 20, 25, 3, 7, 12, 0, 40, 100))
    large = rng.random() < 0.05
    names = rng.sample(CATEGORIES, rng.choice((4, 5, 6)) if large else rng.choice((1, 2, 3, 3, 4)))
    students = rng.sample(STUDENTS, rng.randint(9, 14) if large else rng.randint(3, 6))
    kinds = [rng.choice(("limit", "halves", "ties", "ties", "mixed", "mixed")) for _ in names]
    if len(names) > 2 and rng.random() < 0.3:
        kinds[rng.randrange(len(names))] = rng.choice(("empty", "bonus only"))

    categories, assignments, marks = [], [], []
    numbers = iter(rng.sample(range(10, 100), 60))
    for name, kind in zip(names, kinds):
        minimum = rng.choice((40, 50, 55, 60, 65, 70, 75, 80))
        category = {"name": name, "weight": rng.choice((1, 10, 15, 20, 25, 30, 33, 40, 50, 60, 100)), "drop": 0,
                    "minimum": minimum}
        categories.append(category)
        KINDS[kind](rng, as_of, late, category, students, assignments, marks, numbers)
        if rng.random() < 0.15:
            category["minimum"] = rng.choice((0, 0, 100))

    rng.shuffle(assignments)
    rng.shuffle(marks)
    limits = {category["minimum"] for category in categories} | {0}
    others = [limit for limit in (95, 90, 85, 80, 70, 60, 50, 45, 35, 30, 20, 10) if limit not in limits]
    size = max(len(limits), rng.choice((1, 4, 8, 9, 10, 10, 10)))
    limits |= set(rng.sample(others, min(len(others), size - len(limits))))
    letters = GRADES[:len(limits)]
    return {
        "as_of": as_of.isoformat(), "late_percent": late, "categories": categories, "assignments": assignments,
        "grades": [{"grade": grade, "from": limit} for grade, limit in zip(letters, sorted(limits, reverse=True))],
        "students": students, "marks": marks,
    }


def _assignment(numbers, category, top, due, bonus=False):
    return {"id": f"a{next(numbers)}", "category": category["name"], "max": top, "due": due.isoformat(), "bonus": bonus}


def _mark(student, assignment, points, submitted, excused=False):
    return {"student": student, "assignment": assignment["id"], "points": points, "submitted": submitted.isoformat(),
            "excused": excused}


def _limit(rng, as_of, late, category, students, assignments, marks, numbers):
    """One assignment, with results at the category's minimum or less than half a tenth below it."""
    limit = category["minimum"]
    best = None
    for top in rng.sample(range(20, 101), 81):
        exact, below = [], []
        for days in range(0, 9):
            points, rest = divmod(top * (days * late + limit), 100)
            if points > top or 2 * days * late * top > 100 * points:
                continue
            if rest == 0:
                exact.append((days, points))
            elif 20 * rest < top:
                below.append((days, points))
        if best is None or bool(exact) + bool(below) > bool(best[1]) + bool(best[2]):
            best = (top, exact, below)
        if exact and below:
            break
    top, exact, below = best
    due = as_of - timedelta(days=9)
    assignment = _assignment(numbers, category, top, due)
    assignments.append(assignment)
    for student in students:
        choice = rng.random()
        pool = below if below and choice < 0.45 else exact if exact and choice < 0.8 else None
        days, points = rng.choice(pool) if pool else (rng.randint(-2, 6), rng.randint(0, top))
        marks.append(_mark(student, assignment, points, due + timedelta(days=days), rng.random() < 0.05))


def _halves(rng, as_of, late, category, students, assignments, marks, numbers):
    """Few assignments, all counted, with a sum of `max` that gives exact halves of a tenth."""
    tops = list(rng.choice(HALVES))
    rng.shuffle(tops)
    own = [_assignment(numbers, category, top, as_of - timedelta(days=rng.randint(1, 20))) for top in tops]
    if rng.random() < 0.4:
        own.append(_assignment(numbers, category, rng.choice((5, 10, 20)), as_of - timedelta(days=3), True))
    assignments += own
    for student in students:
        for assignment in own:
            if rng.random() < 0.93:
                due = date.fromisoformat(assignment["due"])
                points = rng.randint(assignment["max"] // 3, assignment["max"])
                marks.append(_mark(student, assignment, points, due - timedelta(days=rng.choice((0, 0, 1, 5)))))


def _ties(rng, as_of, late, category, students, assignments, marks, numbers):
    """Equal shares with different and with equal `max`, around the number of dropped marks."""
    category["drop"] = rng.choice((1, 1, 2, 2, 3, 10))
    tops = [rng.choice((10, 20, 20, 40, 50, 100)) for _ in range(rng.randint(3, 6))]
    own = [_assignment(numbers, category, top, as_of - timedelta(days=rng.randint(1, 15))) for top in tops]
    if rng.random() < 0.5:
        own.append(_assignment(numbers, category, rng.choice((10, 20)), as_of - timedelta(days=2), True))
    assignments += own
    for student in students:
        shares = rng.choice(((0, 5, 5, 8), (5, 6, 6, 9), (0, 0, 7, 9), (4, 8, 10, 10), (3, 5, 7, 9)))
        for assignment in own:
            points = assignment["max"] * rng.choice(shares) // 10
            due, choice = date.fromisoformat(assignment["due"]), rng.random()
            if choice < 0.08 and points == 0:
                continue
            days = rng.choice((1, 1, 2, 3, 6)) if choice > 0.75 else -rng.choice((0, 0, 1, 4))
            marks.append(_mark(student, assignment, points, min(as_of, due + timedelta(days=days)), 0.08 < choice < 0.14))


def _mixed(rng, as_of, late, category, students, assignments, marks, numbers):
    """Work that is late, missing, excused, extra or not yet due, with very different `max`."""
    category["drop"] = rng.choice((0, 0, 0, 1, 2))
    own = []
    for place in range(rng.randint(2, 5)):
        due = as_of + timedelta(days=rng.choice((-40, -20, -9, -6, -3, -2, -1, -1, 0, 0, 1, 5)))
        top = rng.choice((5, 8, 10, 20, 25, 40, 60, 80, 100, rng.randint(1, 100)))
        own.append(_assignment(numbers, category, top, due, place > 0 and rng.random() < 0.3))
    assignments += own
    for student in students:
        good, regular_out = rng.random() < 0.35, rng.random() < 0.07
        for assignment in own:
            due, top, choice = date.fromisoformat(assignment["due"]), assignment["max"], rng.random()
            out = regular_out and not assignment["bonus"]
            if choice < 0.2 and not out:
                continue
            points = rng.randint(top * 9 // 10, top) if good else rng.randint(0, top)
            days = rng.choice((1, 1, 2, 3, 5, 8, 30)) if choice > 0.6 else -rng.choice((0, 0, 1, 3, 10))
            marks.append(_mark(student, assignment, points, min(as_of, due + timedelta(days=days)),
                               out or choice < 0.3))


def _empty(rng, as_of, late, category, students, assignments, marks, numbers):
    """No assignments."""


def _bonus_only(rng, as_of, late, category, students, assignments, marks, numbers):
    """Bonus work alone."""
    due = as_of - timedelta(days=rng.randint(0, 4))
    assignment = _assignment(numbers, category, rng.choice((5, 10, 20)), due, True)
    assignments.append(assignment)
    marks += [_mark(s, assignment, rng.randint(1, assignment["max"]), due) for s in students if rng.random() < 0.8]


KINDS = {"limit": _limit, "halves": _halves, "ties": _ties, "mixed": _mixed, "empty": _empty, "bonus only": _bonus_only}
