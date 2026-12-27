"""Targeted inputs for grade_book: small courses, with students who share the same assignments."""
from datetime import date, timedelta

NAMES = ("homework", "quizzes", "labs", "exams", "project", "essays")
STUDENTS = ("ana", "ben", "cleo", "dan", "eva", "finn", "gus", "hana", "ivo", "jo", "kim", "lea", "mo", "nia", "ole", "pia")
LETTERS = ("A", "B", "C", "D", "E", "F", "G", "H", "I", "J")
SHARES = (0, 1, 1, 2, 2, 3, 3, 4)  # quarters
KINDS = ("single", "sixteenths", "sixteenths", "close", "close", "dropping", "dropping", "dropping", "extra", "extra", "late", "bonus_only", "none")


def _close(unit):
    """{max: [(points, percent)]} with a share just below the percent, all but `max` multiples of `unit`."""
    found = {}
    for top in range(60, 101):
        for points in range(unit, top, unit):
            percent = -(-100 * points // (top * unit)) * unit
            if 0 < 2000 * percent * top - 200000 * points <= 100 * unit * top and percent < 100:
                found.setdefault(top, []).append((points, percent))
    return found


CLOSE = {unit: _close(unit) for unit in (1, 2, 5, 10)}


def generate(rng):
    """One input. `rng` is a random.Random."""
    large = rng.random() < 0.05
    unit = rng.choice((1, 1, 1, 2, 5, 10))  # points, late_percent and limits are multiples of it
    as_of = date(rng.randint(2001, 2098), rng.randint(1, 12), rng.randint(1, 28))
    students = rng.sample(STUDENTS, 15 if large else rng.randint(4, 7))
    count = 6 if large else rng.choice((1, 1, 2, 3, 4, 4))
    kinds = [rng.choice(KINDS) for _ in range(count)]
    plain = rng.random() < 0.2  # no minimum, and totals that hit a limit exactly
    if plain:
        count = rng.choice((1, 1, 2))
        kinds = ["whole"] + [rng.choice(("whole", "bonus_only", "none"))] * (count - 1)
    if not any(kind in ("whole", "single", "sixteenths", "close", "dropping", "extra", "late") for kind in kinds):
        kinds[0] = rng.choice(("single", "dropping", "extra"))
    if not CLOSE[unit]:
        kinds = ["single" if kind == "close" else kind for kind in kinds]
    names = rng.sample(NAMES, count)
    late_percent = rng.choice((0, 5, 10, 10, 20, 25, 50)) if unit in (1, 5) else rng.choice((10, 20, 30))

    categories, assignments = [], []
    for name, kind in zip(names, kinds):
        regular, bonus, drop = _shape(rng, kind, large, unit)
        categories.append({
            "name": name,
            "weight": rng.choice((1, 2, 3, 5, 10, 20, 25, 30, 40, 50)),
            "drop": drop,
            "minimum": 0 if plain else rng.choice((0, 0, 50, 70, 80, 90, 90, 100, 100)),
        })
        for top, extra in [(top, False) for top in regular] + [(top, True) for top in bonus]:
            assignments.append({"category": name, "max": max(top, unit), "bonus": extra,
                                "due": (as_of + timedelta(days=_offset(rng))).isoformat()})
    rng.shuffle(assignments)
    ids = [f"a{n}" for n in range(1, len(assignments) + 1)]
    rng.shuffle(ids)
    assignments = [{"id": name, **assignment} for name, assignment in zip(ids, assignments)]

    marks = []
    for student in students:
        good = rng.random() < 0.5
        for assignment in assignments:
            if rng.random() < 0.84:
                marks.append(_mark(rng, student, assignment, as_of, unit, good))
    rng.shuffle(marks)
    if not plain:
        _aim(rng, categories, assignments, marks, unit)
    limits = []
    for category in (c for c, kind in zip(categories, kinds) if kind == "close"):
        assignment = next(a for a in assignments if a["category"] == category["name"])
        points, percent = rng.choice(CLOSE[unit][assignment["max"]])
        for mark in [mark for mark in marks if mark["assignment"] == assignment["id"]][:2]:
            mark.update(points=points, excused=False, submitted=min(assignment["due"], as_of.isoformat()))
        limits.append(percent)
        if rng.random() < 0.6:
            category["minimum"] = percent
    return {
        "as_of": as_of.isoformat(),
        "late_percent": late_percent,
        "categories": categories,
        "assignments": assignments,
        "grades": _grades(rng, assignments, marks, unit, limits),
        "students": students,
        "marks": marks,
    }


def _shape(rng, kind, large, unit):
    """The `max` of the regular and of the bonus assignments, and the drop."""
    if kind == "single":
        return [rng.choice((16, 80, 80, 20, 40, 50, 100, 90, 97))], [], rng.choice((0, 0, 1))
    if kind == "whole":
        return [rng.choice((20, 40, 50, 100))], [], 0
    if kind == "sixteenths":
        return rng.choice(([16], [80], [80], [48, 32], [60, 20], [90, 70])), [], 0
    if kind == "close":
        return [rng.choice(list(CLOSE[unit]))], [], 0
    if kind == "dropping":
        number = rng.randint(2, 5) + (2 if large else 0)
        tops = rng.choice(((10, 20, 40), (20, 40, 80), (8, 12, 100), (40, 40, 20)))
        return [rng.choice(tops) for _ in range(number)], [20] * rng.choice((0, 0, 1)), rng.choice((1, 1, 2, 2, 3, 10))
    if kind == "extra":
        return [rng.choice((20, 40, 50, 80)) for _ in range(rng.randint(1, 2))], [rng.choice((10, 30, 60))], rng.choice((0, 1))
    if kind == "late":
        return [rng.choice((20, 40, 100, 60)) for _ in range(rng.randint(1, 3))], [], rng.choice((0, 0, 1))
    if kind == "bonus_only":
        return [], [rng.choice((10, 20))], rng.choice((0, 1))
    return [], [], rng.choice((0, 1))


def _offset(rng):
    pick = rng.random()
    if pick < 0.17:
        return 0
    if pick < 0.24:
        return rng.randint(1, 8)
    if pick < 0.36:
        return -1
    return -rng.randint(2, 45)


def _mark(rng, student, assignment, as_of, unit, good):
    top, due = assignment["max"], date.fromisoformat(assignment["due"])
    if top in (16, 80) and unit in (1, 5) and rng.random() < 0.6:
        points = rng.choice([p for p in range(unit, top, 2 * unit) if 2 * p > top or not good])
    elif rng.random() < 0.55:
        points = top * (rng.choice((3, 4, 4)) if good else rng.choice(SHARES)) // 4
    else:
        points = rng.randint(top * 7 // 10 if good else 0, top)
    pick = rng.random()
    if pick < 0.3:
        submitted = due
    elif pick < 0.55:
        submitted = due - timedelta(days=rng.randint(1, 5))
    else:
        submitted = due + timedelta(days=rng.choice((1, 1, 2, 3, 4, 7, 35)))
    return {
        "student": student,
        "assignment": assignment["id"],
        "points": points // unit * unit,
        "submitted": min(submitted, as_of).isoformat(),
        "excused": rng.random() < 0.1,
    }


def _percents(rng, assignments, marks, unit):
    """Whole percents at or just above the share of single marks, multiples of `unit`."""
    tops = {assignment["id"]: assignment["max"] for assignment in assignments if not assignment["bonus"]}
    found = []
    for mark in marks:
        if mark["assignment"] in tops and not mark["excused"]:
            percent = -(-100 * mark["points"] // tops[mark["assignment"]])
            if percent % unit == 0:
                found.append(percent)
    return found


def _aim(rng, categories, assignments, marks, unit):
    for category in categories:
        if rng.random() < 0.35:
            own = [assignment for assignment in assignments if assignment["category"] == category["name"]]
            if found := _percents(rng, own, marks, unit):
                category["minimum"] = rng.choice(found)


def _grades(rng, assignments, marks, unit, close):
    number = rng.choice((2, 5, 7, 9, 9, 9))
    found = _percents(rng, assignments, marks, unit)
    limits = set(rng.sample(found, min(len(found), number // 2)))
    limits.update(rng.sample(range(10, 100, 10 if unit in (2, 10) else 5), number - number // 2))
    limits = sorted(limits - {0, *close})
    limits = sorted([*close, *rng.sample(limits, min(len(limits), 9 - len(close)))], reverse=True)
    limits = sorted({*limits, 0}, reverse=True)
    return [{"grade": letter, "from": limit} for letter, limit in zip(LETTERS, limits)]
