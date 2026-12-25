"""Truth inputs: small round marks, so that ties, halves and exact limits are common. No grader sees them."""
from datetime import date, timedelta


def generate(rng):
    """One input. `rng` is a random.Random."""
    return rng.choice([_mixed, _mixed, _mixed, _ties, _ties, _late, _halves, _just_below, _sparse, _extreme])(rng)


def _input(rng, categories, assignments, students, marks, limits=None, **fields):
    limits = rng.choice([[90, 80, 70, 60], [75, 50, 25], [100, 50], [95, 60, 40, 20, 10], []]) if limits is None else limits
    rng.shuffle(marks)
    return {
        "as_of": _DAY.isoformat(), "late_percent": rng.choice([0, 5, 10, 10, 20, 25]), "categories": categories,
        "assignments": assignments,
        "grades": [{"grade": grade, "from": limit} for grade, limit in zip("ABCDEF", [*limits, 0])],
        "students": students, "marks": marks,
    } | fields


_DAY = date(2024, 3, 1)  # the day after a leap day


def _categories(rng, count, drops=(0, 1, 1, 2, 3)):
    return [
        {"name": name, "weight": rng.choice([1, 1, 10, 20, 30, 50, 100]), "drop": rng.choice(drops),
         "minimum": rng.choice([0, 0, 40, 50, 50, 60, 75, 80])}
        for name in rng.sample(["hw", "quiz", "lab", "exam", "essay", "talk"], count)
    ]


def _assignments(rng, categories, count, maxima=(1, 2, 4, 5, 8, 10, 10, 20, 40, 50, 100), bonus=0.2, latest=3):
    ids = rng.sample(range(1, 100), count)
    return [
        {"id": f"a{number}", "category": rng.choice(categories)["name"], "max": rng.choice(maxima),
         "due": (_DAY + timedelta(days=rng.randint(-6, latest))).isoformat(), "bonus": rng.random() < bonus}
        for number in ids
    ]


def _marks(rng, students, assignments, missing=0.2, excused=0.15, late=0.3, shares=(0, 1, 2, 2, 3, 3, 4, 4)):
    marks = []
    for student in students:
        for assignment in assignments:
            if rng.random() < missing:
                continue
            due = date.fromisoformat(assignment["due"])
            days = rng.randint(1, 7) if rng.random() < late else rng.randint(-3, 0)
            points = assignment["max"] * rng.choice(shares) // 4 if rng.random() < 0.6 else rng.randint(0, assignment["max"])
            marks.append({
                "student": student, "assignment": assignment["id"], "points": points,
                "submitted": min(_DAY, due + timedelta(days=days)).isoformat(), "excused": rng.random() < excused,
            })
    return marks


def _students(rng, most=3):
    return rng.sample(["zoe", "al", "Bo", "s4"], rng.randint(1, most))


def _mixed(rng):
    """A bit of everything."""
    categories = _categories(rng, rng.randint(1, 4))
    assignments = _assignments(rng, categories, rng.randint(0, 12))
    students = _students(rng)
    return _input(rng, categories, assignments, students, _marks(rng, students, assignments))


def _ties(rng):
    """Equal shares with equal and different maxima, around the number of dropped marks."""
    categories = _categories(rng, rng.randint(1, 2), drops=(1, 1, 2, 3))
    assignments = _assignments(rng, categories, rng.randint(2, 8), maxima=(4, 8, 8, 20), bonus=0.1, latest=0)
    students = _students(rng)
    marks = _marks(rng, students, assignments, missing=0.15, excused=0.1, late=0.05, shares=(0, 2, 2, 3, 4))
    return _input(rng, categories, assignments, students, marks)


def _late(rng):
    """Mostly late work, with deductions around half of the points."""
    categories = _categories(rng, rng.randint(1, 2), drops=(0, 0, 1))
    assignments = _assignments(rng, categories, rng.randint(1, 5), bonus=0.25, latest=0)
    students = _students(rng)
    return _input(rng, categories, assignments, students, _marks(rng, students, assignments, 0.05, 0.05, 0.8))


def _halves(rng):
    """One or two categories whose totals land on or just beside a grade limit, a minimum or half a tenth."""
    categories = _categories(rng, rng.randint(1, 2), drops=(0,))
    assignments = [
        {"id": f"a{n}", "category": category["name"], "max": rng.choice([80, 80, 100, 16]),
         "due": _DAY.isoformat(), "bonus": False}
        for n, category in enumerate(categories * rng.randint(1, 3))
    ]
    students = _students(rng)
    marks = _marks(rng, students, assignments, 0, 0, 0)
    limits = sorted(rng.sample(range(5, 100, 5), 5), reverse=True)
    for mark in marks:
        top = next(assignment["max"] for assignment in assignments if assignment["id"] == mark["assignment"])
        mark["points"] = min(top, max(0, top * rng.choice(limits) // 100 + rng.choice([-1, 0, 0, 0, 1])))
    return _input(rng, categories, assignments, students, marks, limits=limits)


def _just_below(rng):
    """One category, less than a twentieth of a percent below a grade limit that may also be its minimum."""
    limits = []
    while not limits:
        maxima = [rng.randint(20, 100) for _ in range(rng.randint(1, 4))]
        whole = sum(maxima)
        limits = [limit for limit in range(1, 100) if 0 < limit * whole % 100 <= whole // 20]
    limit = rng.choice(limits)
    category = _categories(rng, 1, drops=(0,))[0] | {"minimum": rng.choice([0, limit, limit])}
    assignments, marks, left = [], [], limit * whole // 100
    for number, top in enumerate(maxima):
        assignments.append({"id": f"a{number}", "category": category["name"], "max": top, "due": _DAY.isoformat(), "bonus": False})
        marks.append({"student": "al", "assignment": f"a{number}", "points": min(top, left), "submitted": _DAY.isoformat(),
                      "excused": False})
        left -= min(top, left)
    others = rng.sample([other for other in range(1, 100) if other != limit], 3)
    return _input(rng, [category], assignments, ["al"], marks, limits=sorted([limit, *others], reverse=True))


def _sparse(rng):
    """Few assignments and many excuses, so that categories stay without regular marks or without any."""
    categories = _categories(rng, rng.randint(1, 5))
    assignments = _assignments(rng, categories, rng.randint(0, 5), bonus=0.4, latest=5)
    students = _students(rng)
    return _input(rng, categories, assignments, students, _marks(rng, students, assignments, 0.4, 0.4))


def _extreme(rng):
    """The biggest sizes and numbers the spec allows."""
    students = [f"s{n}" for n in range(rng.choice([1, 2, 3, 30]))]
    categories = [category | {"drop": rng.choice([0, 10])} for category in _categories(rng, 6)]
    assignments = _assignments(rng, categories, rng.choice([1, 40]), maxima=(1, 97, 99, 100))
    for assignment in assignments:
        assignment["due"] = rng.choice(["2000-01-05", "2024-02-28", "2024-02-29", "2024-03-01", "2099-12-31"])
    limits = rng.choice([[], [100], list(range(100, 10, -10))[:5]])
    marks = _marks(rng, students, assignments)
    return _input(rng, categories, assignments, students, marks, limits=limits, late_percent=rng.choice([0, 1, 100]))
