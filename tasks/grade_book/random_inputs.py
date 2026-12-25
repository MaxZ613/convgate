"""The graders' random inputs: plain ranges, written from spec.md before any solution existed.

Nothing here aims at equal marks, grade limits or empty categories, on purpose. Don't tune it to catch more.
"""
from datetime import date, timedelta

CATEGORIES = ("homework", "quizzes", "labs", "exams")
STUDENTS = ("ana", "ben", "cleo", "dan", "eva", "finn")


def generate(rng):
    """One input. `rng` is a random.Random."""
    as_of = date(2024, 1, 1) + timedelta(days=rng.randint(0, 700))
    names = rng.sample(CATEGORIES, rng.randint(1, 4))
    assignments = [_assignment(rng, n, names, as_of) for n in range(1, rng.randint(1, 16))]
    students = rng.sample(STUDENTS, rng.randint(1, 6))
    limits = sorted(rng.sample(range(40, 96), 4), reverse=True)
    marks = [
        _mark(rng, student, assignment, as_of)
        for student in students for assignment in assignments if rng.random() < 0.85
    ]
    rng.shuffle(marks)
    return {
        "as_of": as_of.isoformat(),
        "late_percent": rng.randint(0, 20),
        "categories": [
            {"name": name, "weight": rng.randint(5, 60), "drop": rng.randint(0, 2), "minimum": rng.randint(0, 60)}
            for name in names
        ],
        "assignments": assignments,
        "grades": [{"grade": grade, "from": limit} for grade, limit in zip("ABCDF", [*limits, 0])],
        "students": students,
        "marks": marks,
    }


def _assignment(rng, number, categories, as_of):
    return {
        "id": f"a{number}",
        "category": rng.choice(categories),
        "max": rng.randint(5, 100),
        "due": (as_of + timedelta(days=rng.randint(-60, 10))).isoformat(),
        "bonus": rng.random() < 0.15,
    }


def _mark(rng, student, assignment, as_of):
    submitted = min(as_of, date.fromisoformat(assignment["due"]) + timedelta(days=rng.randint(-5, 5)))
    return {
        "student": student,
        "assignment": assignment["id"],
        "points": rng.randint(0, assignment["max"]),
        "submitted": submitted.isoformat(),
        "excused": rng.random() < 0.1,
    }
