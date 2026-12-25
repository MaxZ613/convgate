"""Small courses with results on exact halves of a tenth, equal shares, late work, and due dates around `as_of`."""
from datetime import date, timedelta

DAY = timedelta(days=1)
# Points of these assignments make results that are an exact half of a tenth: 1/16, 1/80 and 1/400 are 62.5, 12.5, 2.5 tenths.
HALVES = [[16], [10, 6], [4, 12], [8, 8], [80], [20, 60], [30, 50], [20, 20, 40], [64, 16], [100, 100, 100, 100], [90, 100, 100, 60, 50]]
GRADES = ["A1", "A2", "B1", "B2", "C1", "C2", "D1", "D2", "E", "F"]


def generate(rng):
    as_of = date(rng.randint(2000, 2099), rng.randint(1, 12), rng.randint(1, 28))
    if rng.random() < 0.3:
        as_of = rng.choice([date(2024, 3, 1), date(2023, 3, 1), date(2024, 1, 1), date(2000, 3, 2), date(2096, 2, 29)])
    as_of = max(as_of, date(2000, 3, 1))
    percent = rng.choice([5, 10, 10, 20, 20, 25, 3, 7, 0, 100])
    steps = rng.choice([4, 7, 9, 9])
    limits = sorted(rng.sample([5, 10, 20, 25, 30, 40, 45, 50, 60, 65, 70, 75, 80, 85, 90, 95, 100], steps), reverse=True) + [0]
    grades = [{"grade": grade, "from": limit} for grade, limit in zip(GRADES, limits)]
    students = [f"s{n}" for n in rng.sample(range(100), rng.randint(3, 5))]

    categories, assignments, marks = [], [], []
    kinds = ["plain"] + [rng.choice(["plain", "mixed", "mixed", "mixed", "empty"]) for _ in range(rng.randint(0, 3))]
    if len(kinds) > 1 and "mixed" not in kinds:
        kinds[-1] = "mixed"
    if rng.random() < 0.1:
        kinds[0] = "mixed"
    rng.shuffle(kinds)
    weights = rng.choice([[10, 20, 30, 40], [1, 1, 2, 3], [25, 25, 50, 100], [15, 35, 7, 3]])
    for c, kind in enumerate(kinds):
        name = f"cat{c}"
        # Few steps down the grades are lost at the end of the list, so high limits go with many grades.
        minimum = rng.choice([0, 40, 50, 60, 70, 80, 90, 100])
        if kind == "plain":  # nothing is dropped or left out, so the sum of `max` is the same for everybody
            tops, drop = rng.choice(HALVES), 0
        elif kind == "mixed":
            size = rng.randint(2, 6)
            tops = [rng.choice([5, 10, 20, 20, 20, 40, 40, 100]) for _ in range(size)]
            drop = rng.choice([0, 1, 1, 2, 2, 3, size, 10])
        else:
            tops, drop = [], rng.randint(0, 2)
        categories.append({"name": name, "weight": rng.choice(weights), "drop": drop, "minimum": minimum})
        rows = [(top, False) for top in tops]
        rows += [(rng.choice([4, 10, 20, 50]), True) for _ in range(rng.choice([0, 1, 1, 2]))]
        rng.shuffle(rows)
        for top, bonus in rows:
            back = rng.choice([1, 1, 2, 3, 5, 10, 40]) if kind == "plain" and not bonus else \
                rng.choice([0, 0, 1, 1, 2, 3, 5, 10, 40, -1, -20])
            due = min(as_of - back * DAY, date(2099, 12, 31))
            name_of = f"w{len(assignments)}"
            assignments.append({"id": name_of, "category": name, "max": top, "due": due.isoformat(), "bonus": bonus})
            for student in students:
                chance = rng.random()
                if chance < (0.1 if kind == "plain" else 0.25):
                    continue  # missing
                share = rng.choice([0, 0.5, 0.5, 0.8, 1, rng.random(), rng.random()])
                late = rng.choice([0, 0, 0, 1, 1, 2, 4, 30]) if due < as_of else 0
                submitted = min(as_of, due + late * DAY) - (rng.randint(0, 9) * DAY if late == 0 else 0 * DAY)
                marks.append({"student": student, "assignment": name_of, "points": round(share * top),
                              "submitted": submitted.isoformat(),
                              "excused": chance > 0.88 and (kind != "plain" or bonus)})
    mixed = list(range(len(assignments)))
    rng.shuffle(mixed)
    rng.shuffle(marks)
    return {"as_of": as_of.isoformat(), "late_percent": percent, "categories": categories,
            "assignments": [assignments[i] for i in mixed], "grades": grades, "students": students, "marks": marks}
