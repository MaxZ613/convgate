"""Targeted inputs for the grade book."""
from datetime import date, timedelta

NAMES = ("homework", "quizzes", "labs", "exams", "essays", "project")
STUDENTS = ("zoe", "ana", "ben", "Cleo", "dan", "eva", "finn", "Gus", "hal", "ida", "jo", "kim")
LETTERS = "ABCDEFGHIJ"
DAYS = ((2024, 3, 1), (2024, 3, 2), (2023, 3, 1), (2024, 1, 2), (2025, 1, 1), (2024, 12, 31), (2020, 3, 1), (2023, 11, 3))
ROUND_MAX = (5, 10, 10, 20, 20, 25, 40, 50, 50, 100)
SHARES = (0, 20, 40, 40, 60, 60, 80, 100)
SUMS = ((16,), (10, 6), (80,), (30, 50), (20, 20, 40), (100, 100, 100, 100), (37, 43), (11, 5), (60, 20), (90, 70))
AT = [(top, k * top // 100, k) for top in range(3, 101) for k in range(35, 98) if k * top % 100 == 0]
BELOW = [(top, k * top // 100, k) for top in range(20, 101) for k in range(35, 100) if 0 < 20 * (k * top % 100) <= top]


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    large = rng.random() < 0.05
    as_of = date(*rng.choice(DAYS)) if rng.random() < 0.6 else date(2024, 1, 1) + timedelta(days=rng.randint(0, 900))
    late_percent = rng.choice((0, 1, 3, 5, 5, 10, 10, 10, 15, 20, 20, 25, 50, 100))
    students = rng.sample(STUDENTS, 12 if large else rng.randint(4, 8))

    top, points, limit = rng.choice(AT if rng.random() < 0.5 else BELOW)
    styles = ["limit", "drops", rng.choice(("sum", "pair", "sum", "pair", "drops"))]
    if rng.random() < 0.5 or large:
        styles.append(rng.choice(("drops", "drops", "few", "few", "bonus", "none")))
    if large:
        styles.append("drops")
    rng.shuffle(styles)
    names = rng.sample(NAMES, len(styles))
    same_weight = rng.random() < 0.25

    categories, assignments, marks, solo = [], [], [], rng.sample(students, 2)
    away = rng.choice(students) if rng.random() < 0.3 else None
    for name, style in zip(names, styles):
        rows = _rows(rng, style, top)
        regular = sum(not bonus for _, bonus in rows)
        if style in ("limit", "sum", "pair"):
            drop = 0
        elif style == "few":
            drop = rng.choice((regular, regular + 1, 10))
        else:
            drop = rng.choice((1, 1, 2, 2, 3))
        if style == "limit":
            minimum = rng.choice((limit, limit, 0))
        else:
            minimum = rng.choice((0, 20, 40, 50, 60, 75, 80, 100))
        weight = 10 if same_weight else rng.choice((1, 2, 3, 7, 10, 20, 25, 30, 40, 45, 60, 100))
        categories.append({"name": name, "weight": weight, "drop": drop, "minimum": minimum})
        for most, bonus in rows:
            offset = -rng.randint(1, 45) if style in ("limit", "sum", "pair") else rng.choice(
                (0, 0, 1, 12, -1, -1, -2, -3, -5, -9, -20, -33, -60))
            assignments.append({"id": "", "category": name, "max": most,
                                "due": (as_of + timedelta(days=offset)).isoformat(), "bonus": bonus, "style": style})
    if rng.random() < 0.8:
        rng.shuffle(assignments)
    numbers = rng.sample(range(1, 60), len(assignments))
    for number, assignment in zip(numbers, assignments):
        assignment["id"] = f"a{number}"

    for student in students:
        for assignment in assignments:
            style = assignment["style"]
            if student == away and student not in solo:
                mark = _mark(rng, as_of, assignment, rng.randint(0, assignment["max"]), "excused")
            elif style == "limit":
                given = points if student in solo else rng.randint(max(points - 1, 0), min(points + 1, top))
                mark = _mark(rng, as_of, assignment, given, "on time")
            elif student == solo[0] and not assignment["bonus"]:
                mark = _mark(rng, as_of, assignment, rng.randint(0, assignment["max"]), "excused")
            elif style in ("sum", "pair"):
                mark = _mark(rng, as_of, assignment, rng.randint(0, assignment["max"]), "on time")
            else:
                most = assignment["max"]
                share = rng.choice(SHARES)
                given = share * most // 100 if rng.random() < 0.65 else rng.randint(0, most)
                if assignment["bonus"] and rng.random() < 0.7:
                    given = most
                how = rng.choices(("on time", "late", "excused", "missing"), (45, 28, 10, 17))[0]
                mark = _mark(rng, as_of, assignment, given, how)
            if mark:
                marks.append({"student": student, "assignment": assignment["id"], **mark})
    rng.shuffle(marks)
    for assignment in assignments:
        del assignment["style"]
    return {"as_of": as_of.isoformat(), "late_percent": late_percent, "categories": categories,
            "assignments": assignments, "grades": _grades(rng, limit, large), "students": students, "marks": marks}


def _rows(rng, style, top):
    """[(max, bonus)] for one category."""
    if style == "limit":
        return [(top, False)]
    if style == "sum":
        return [(most, False) for most in rng.choice(SUMS)]
    if style == "pair":
        most = rng.choice((7, 9, 13, 19, 23, 30, 37, 45))
        return [(most, False)] * rng.choice((2, 2, 4))
    if style == "few":
        rows = [(rng.choice(ROUND_MAX), False) for _ in range(rng.randint(1, 2))]
        return rows + [(rng.choice((5, 10, 40)), True)] * rng.randint(0, 1)
    if style == "bonus":
        return [(rng.choice(ROUND_MAX), True) for _ in range(rng.randint(1, 2))]
    if style == "none":
        return []
    most = rng.choice(ROUND_MAX)
    rows = [(most, False), (most, False)] + [(rng.choice(ROUND_MAX), False) for _ in range(rng.randint(1, 3))]
    if rng.random() < 0.5:
        rows.append((rng.choice((4, 10, 30, 100)), True))
    return rows


def _mark(rng, as_of, assignment, points, how):
    due = date.fromisoformat(assignment["due"])
    if how == "missing":
        return None
    if how == "excused":
        points = rng.choice((0, assignment["max"], points))
        submitted = due + timedelta(days=rng.randint(-3, 5))
    elif how == "late":
        submitted = due + timedelta(days=rng.choice((1, 1, 1, 2, 2, 3, 4, 7, 30)))
    else:
        submitted = due - timedelta(days=rng.choice((0, 0, 1, 6)))
    return {"points": points, "submitted": min(submitted, as_of).isoformat(), "excused": how == "excused"}


def _grades(rng, limit, large):
    size = 10 if large else rng.choice((2, 4, 5, 6, 7, 8))
    others = [k for k in range(5, 101, 5) if k != limit]
    limits = sorted([limit, *rng.sample(others, size - 2)], reverse=True)
    return [{"grade": letter, "from": k} for letter, k in zip(LETTERS, [*limits, 0])]
