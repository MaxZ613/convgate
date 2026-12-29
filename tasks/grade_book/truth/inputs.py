"""Truth inputs: small round marks, so that ties, halves and exact limits are common. No grader sees them."""
from datetime import date, timedelta
from fractions import Fraction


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


# Added on 2026-12-29 for the three gaps in docs/truth-gaps.md. Nothing above uses it.

def _at_limit(rng):
    """A category result exactly at its `minimum`, or a total exactly at a `from`, where one step decides the grade."""
    aimed, kind = rng.random() < 0.5, rng.choice(["minimum", "from"])
    way, small = rng.choice(["share", "percent", "percent", "parts"]), rng.random() < 0.5
    while True:
        data = _book(rng, small, (10, 20, 25, 40, 50, 50, 100, 100))
        results = _results(data, rng.choice(data["students"]))
        if kind == "minimum" and results:
            category = rng.choice([category for category in data["categories"] if category["name"] in results])
            limit = results[category["name"]] * 100
            if limit % 1 or not 0 < limit < 100 or aimed and float(limit / 100) * 100 >= limit:
                continue
            category["minimum"] = int(limit)
        elif len(results) > 1:
            limit = _reweighted(rng, data, results, lambda total: total % 1 == 0 and 0 < total < 100, way if aimed else None)
            if limit is None:
                continue
            limits = {int(limit), 0, *rng.sample(range(1, 100), rng.randint(0, 4))}
            data["grades"] = [{"grade": grade, "from": low} for grade, low in zip("ABCDEF", sorted(limits, reverse=True))]
        else:
            continue
        below = sum(results.get(category["name"], 1) * 100 < category["minimum"] for category in data["categories"])
        if below + sum(grade["from"] > _total(data, results) for grade in data["grades"]) < len(data["grades"]) - 1:
            return data


def _half_tenths(rng):
    """A category result or a total that lies exactly on half a tenth of a percent."""
    aimed, kind = rng.random() < 0.5, rng.choice(["result", "total", "total"])
    way, small = rng.choice(["share", "percent", "parts"]), rng.random() < 0.5
    while True:
        data = _book(rng, small, (16, 32, 40, 48, 50, 80, 80, 100))
        results = _results(data, rng.choice(data["students"]))
        if kind == "total":
            if len(results) > 1 and _reweighted(rng, data, results, lambda total: total * 2 % 2 == 1, way if aimed else None, 1000):
                return data
        elif any(share * 2000 % 2 == 1 and (not aimed or float(share) * 100 * 10 < share * 1000) for share in results.values()):
            return data


def _late_ties(rng):
    """Two marks with equal shares, at least one of them after a deduction: one is dropped and the other is not."""
    aimed, small = rng.random() < 0.5, rng.random() < 0.5
    while True:
        data = _book(rng, small, (10, 20, 25, 30, 40, 50, 60, 100), late=0.8)
        data["late_percent"] = rng.choice([1, 2, 3, 5, 5, 7, 10, 10, 15, 20])
        for category in rng.sample(data["categories"], len(data["categories"])):
            for student in data["students"]:
                given = {mark["assignment"]: mark["points"] for mark in data["marks"] if mark["student"] == student}
                rows = sorted(row for row in _shares(data, student, category) if not row[4])
                near = {row[2]: row[0] for row in _shares(data, student, category, float)}
                for number, (one, two) in enumerate(zip(rows, rows[1:]), 1):
                    if one[0] != two[0] or one[0] == 0 or number > 10 or (one[1] == two[1] and rng.random() < 0.8):
                        continue
                    late = any(given[data["assignments"][row[2]]["id"]] > row[3] for row in (one, two))
                    if late and (not aimed or near[one[2]] != near[two[2]]):
                        category["drop"] = number
                        return data


def _book(rng, small, maxima, late=0.3):
    """A small or a larger grade book."""
    categories = _categories(rng, rng.randint(1, 2 if small else 5), (0, 0, 0, 1, 2))
    assignments = _assignments(rng, categories, rng.randint(2, 4) if small else rng.randint(4, 16), maxima, 0.1, 1)
    students = _students(rng, 1 if small else 4)
    return _input(rng, categories, assignments, students, _marks(rng, students, assignments, 0.1, 0.1, late))


def _shares(data, student, category, number=Fraction):
    """[(share, -max, place, points, bonus)] of the marks that count. `number` is float to see where floats go wrong."""
    marks, rows = {mark["assignment"]: mark for mark in data["marks"] if mark["student"] == student}, []
    for place, assignment in enumerate(data["assignments"]):
        mark, top = marks.get(assignment["id"]), assignment["max"]
        if assignment["category"] != category["name"] or (mark["excused"] if mark else assignment["due"] >= data["as_of"]):
            continue
        points = number(0)
        if mark:
            days = max(0, (date.fromisoformat(mark["submitted"]) - date.fromisoformat(assignment["due"])).days)
            points = mark["points"] - min(days * (data["late_percent"] / number(100)) * top, mark["points"] / number(2))
        rows.append((points / top, -top, place, points, assignment["bonus"]))
    return rows


def _results(data, student):
    """{category: its exact result as a share} for the categories that have one."""
    results = {}
    for category in data["categories"]:
        rows = _shares(data, student, category)
        regular = sorted(row for row in rows if not row[4])
        kept = regular[min(category["drop"], max(0, len(regular) - 1)):]
        if kept:
            points = sum(row[3] for row in kept) + sum(row[3] for row in rows if row[4])
            results[category["name"]] = min(Fraction(1), points / -sum(row[1] for row in kept))
    return results


def _total(data, results, way="share", whole=100):
    """The total, with `whole` (100 or 1000) for 100 percent, in one of three ways that differ only if the results are floats."""
    pairs = [(category["weight"], results[category["name"]]) for category in data["categories"] if category["name"] in results]
    weights = sum(weight for weight, _ in pairs)
    if way == "share":
        return sum(weight * share for weight, share in pairs) / weights * whole
    if way == "percent":
        return sum(weight * (share * 100) for weight, share in pairs) / weights * (whole // 100)
    return sum(weight / weights * (share * 100) for weight, share in pairs) * (whole // 100)


def _reweighted(rng, data, results, wanted, way, whole=100):
    """Tries new weights until the total is as wanted and, if `way` is given, floats fall below it. The total, or None."""
    floats = {name: float(share) for name, share in results.items()}
    for _ in range(30):
        for category in data["categories"]:
            category["weight"] = rng.choice([1, 10, 20, 25, 30, 40, 50, 100, rng.randint(1, 100)])
        total = _total(data, results, whole=whole)
        if wanted(total) and (way is None or _total(data, floats, way, whole) < total):
            return total
    return None


GAPS = [("exact_limit", 150, _at_limit), ("exact_half", 150, _half_tenths), ("late_tie", 150, _late_ties)]
