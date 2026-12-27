"""The targeted inputs for grade_book: limits hit exactly or nearly, equal shares, late, missing, excused and bonus work."""
import string
from datetime import date, timedelta

STUDENTS = ("ana", "ben", "cleo", "dan", "eva", "finn", "gus", "hana")
CATEGORIES = ("homework", "quizzes", "labs", "exams", "project", "essays")
EVEN_SUMS = (16, 20, 40, 50, 80, 80, 80, 100)


def generate(rng):
    """One input. `rng` is a random.Random."""
    kind = rng.random()
    if kind < 0.04:
        return _tiny(rng)
    return _Book(rng, large=kind > 0.97).data


def _tiny(rng):
    """Almost nothing in it: no assignments, no marks or a single grade."""
    as_of = date(2024, 2, 28) + timedelta(days=rng.randint(0, 3))
    assignments = [
        {"id": f"t{n}", "category": "labs", "max": rng.choice((1, 8, 100)), "bonus": rng.random() < 0.4,
         "due": (as_of + timedelta(days=rng.randint(-1, 1))).isoformat()}
        for n in range(rng.randint(0, 3))
    ]
    return {
        "as_of": as_of.isoformat(),
        "late_percent": rng.choice((0, 10, 100)),
        "categories": [{"name": name, "weight": rng.randint(1, 100), "drop": rng.randint(0, 2),
                        "minimum": rng.choice((0, 1, 100))} for name in ("labs", "exams")],
        "assignments": assignments,
        "grades": rng.choice(([{"grade": "P", "from": 0}], [{"grade": "P", "from": 50}, {"grade": "N", "from": 0}])),
        "students": ["ana", "ben"],
        "marks": [{"student": "ana", "assignment": a["id"], "points": rng.choice((0, a["max"])),
                   "submitted": as_of.isoformat(), "excused": rng.random() < 0.2} for a in assignments],
    }


class _Book:
    def __init__(self, rng, large):
        self.rng = rng
        year = rng.choice((2023, 2024, 2024, 2025, 2000, 2099))
        self.as_of = date(year, rng.choice((3, 3, 1, 5, 7, 11, 12)), rng.randint(1, 28))
        if year == 2000:
            self.as_of = self.as_of.replace(month=5)
        self.percent = rng.choice((0, 1, 2, 3, 5, 5, 5, 7, 10, 10, 10, 15, 20, 25, 34, 50, 100))
        self.used, self.assignments, self.marks = set(), [], {}
        self.limits, self.hits = set(), {}

        names = rng.sample(CATEGORIES, 6)
        even, near, dropping, other = names[:4]
        self.even = self._category(even, self._parts(rng.choice(EVEN_SUMS), rng.randint(2, 3)))
        self.near = self._category(near, self._parts(rng.choice((21, 33, 47, 63, 77, 91, 111, 119, 137, 143)), rng.randint(2, 3)))
        top = rng.choice((10, 20, 25, 50))
        count = rng.randint(6, 14) if large else rng.randint(3, 5)
        self.dropping = self._category(dropping, [rng.choice((top, top, 2 * top, 2 * top, 5, 30, 100)) for _ in range(count)])
        self.bonus = [self._assignment(name, rng.choice((3, 5, 10, 20)), True) for name in (even, dropping)
                      if rng.random() < 0.7]
        drops = {even: 0, near: 0, dropping: min(10, rng.choice((1, 1, 2, 2, 3, count - 1, count + 1)))}
        used = [even, near, dropping]
        if rng.random() < 0.4:
            used.append(other)
            drops[other] = rng.choice((0, 1, 2))
            for _ in range(rng.randint(0, 2)):
                self.bonus.append(self._assignment(other, rng.choice((5, 40)), rng.random() < 0.6))

        students = list(STUDENTS)
        if large:
            students += [f"s{n}" for n in range(rng.randint(4, 14))]
        rng.shuffle(students)
        students = students if large else students[:rng.randint(4, 6)]
        roles = [self._only_even, self._only_near, self._solid]
        for n, student in enumerate(students):
            (roles[n] if n < 3 else rng.choice((self._any, self._any, self._any, self._equal, self._solid, self._only_near)))(student)

        rng.shuffle(used)
        order = self.assignments[:]
        rng.shuffle(order)
        marks = list(self.marks.values())
        rng.shuffle(marks)
        shown = students[:]
        rng.shuffle(shown)
        self.data = {
            "as_of": self.as_of.isoformat(),
            "late_percent": self.percent,
            "categories": [{"name": name, "weight": rng.choice((rng.randint(1, 12), rng.randint(1, 100))),
                            "drop": drops[name], "minimum": self._minimum(name)} for name in used],
            "assignments": order,
            "grades": self._grades(),
            "students": shown,
            "marks": marks,
        }

    def _parts(self, total, count):
        """`total` as a sum of `count` whole numbers from 1 to 100."""
        while True:
            cuts = sorted(self.rng.sample(range(1, total), count - 1))
            parts = [high - low for low, high in zip([0, *cuts], [*cuts, total])]
            if max(parts) <= 100:
                return parts

    def _category(self, name, tops):
        return [self._assignment(name, top, False) for top in tops]

    def _assignment(self, category, top, bonus):
        rng = self.rng
        name = None
        while name is None or name in self.used:
            name = rng.choice(string.ascii_letters) + str(rng.randint(1, 30))
        self.used.add(name)
        days = rng.choice((1, 1, 2, 5, 8, 12, 20, 30, 45, 60, 60, 0, -1, -9))
        due = min(self.as_of + timedelta(days=-days), date(2099, 12, 31))
        new = {"id": name, "category": category, "max": top, "due": due.isoformat(), "bonus": bonus}
        self.assignments.append(new)
        return new

    def _mark(self, student, assignment, points, late=0, excused=False):
        """`late` below 1 is on time."""
        due = date.fromisoformat(assignment["due"])
        day = min(self.as_of, due + timedelta(days=late))
        self.marks[student, assignment["id"]] = {
            "student": student, "assignment": assignment["id"], "points": points, "submitted": day.isoformat(),
            "excused": excused}

    def _excuse(self, student, assignments):
        for a in assignments:
            self._mark(student, a, self.rng.randint(0, a["max"]), self.rng.randint(-2, 6), True)

    def _spread(self, student, assignments, points):
        """`points` in all, over the assignments."""
        given = {a["id"]: 0 for a in assignments}
        while points:
            a = self.rng.choice([a for a in assignments if given[a["id"]] < a["max"]])
            step = self.rng.randint(1, min(points, a["max"] - given[a["id"]]))
            given[a["id"]] += step
            points -= step
        for a in assignments:
            if given[a["id"]] or a["due"] >= self.as_of.isoformat() or self.rng.random() < 0.5:
                self._mark(student, a, given[a["id"]], -self.rng.choice((0, 0, 1, 4)))

    def _others(self, student, assignments):
        ids = {a["id"] for a in assignments}
        self._excuse(student, [a for a in self.assignments if a["id"] not in ids])

    def _hit(self, category, percent):
        if self.rng.random() < 0.7:
            self.limits.add(percent)
        else:
            self.hits[category] = percent

    def _only_even(self, student):
        """A result of a whole percent, or exactly between two tenths."""
        total = sum(a["max"] for a in self.even)
        whole = [n for n in range(total + 1) if 100 * n % total == 0]
        half = [n for n in range(total) if 2000 * n % total == 0 and 2000 * n // total % 2]
        points = self.rng.choice(half if half and self.rng.random() < 0.5 else whole)
        if 100 * points % total == 0:
            self._hit(self.even[0]["category"], 100 * points // total)
        self._spread(student, self.even, points)
        self._others(student, self.even)

    def _only_near(self, student):
        """A result just below or just above a whole percent."""
        total = sum(a["max"] for a in self.near)
        below = [n for n in range(1, total) if 0 < -100 * n % total * 20 < total]
        above = [n for n in range(1, total) if 0 < 100 * n % total * 20 < total]
        points = self.rng.choice(below if self.rng.random() < 0.7 else above)
        self._hit(self.near[0]["category"], (200 * points + total) // (2 * total))
        self._spread(student, self.near, points)
        self._others(student, self.near)

    def _solid(self, student):
        """Good work, everywhere and mostly on time."""
        for a in self.assignments:
            late = self.rng.choice((-3, 0, 0, 0, 0, 0, 1))
            self._mark(student, a, self.rng.randint((3 * a["max"] + 4) // 5, a["max"]), late)

    def _any(self, student):
        rng = self.rng
        good = rng.random()
        for a in self.assignments:
            what = rng.random()
            points = rng.choice((a["max"], rng.randint(0, a["max"]), int(a["max"] * good), a["max"] // 2))
            if what < 0.12:
                self._excuse(student, [a])
            elif what < 0.85:
                self._mark(student, a, points, rng.choice((-2, 0, 0, 1, 2, 2, 4, 6, 10, 30)))

    def _equal(self, student):
        """Equal shares, and full marks with bonus work on top."""
        rng = self.rng
        share = rng.choice(((1, 5), (1, 2), (4, 5), (1, 1), (1, 1)))
        for a in self.assignments:
            if rng.random() < 0.9:
                self._mark(student, a, a["max"] * share[0] // share[1], rng.choice((-1, 0, 0, 0, 0, 0, 0, 3)))

    def _minimum(self, name):
        if name in self.hits:
            return self.hits[name]
        return self.rng.choice((0, 0, 40, 50, 60, 75, 90, 100, self.rng.randint(0, 100)))

    def _grades(self):
        rng = self.rng
        limits = {n for n in self.limits if 0 < n < 100}
        count = max(len(limits), rng.choice((3, 5, 7, 9, 9)))
        while len(limits) < count:
            limits.add(rng.choice((rng.randint(1, 99), 10 * rng.randint(1, 9))))
        if rng.random() < 0.08:
            limits = {*sorted(limits)[1:], 100}
        froms = [*sorted(limits, reverse=True), 0]
        letters = list("ABCDEFGHIJ")
        if rng.random() < 0.5:
            rng.shuffle(letters)
        return [{"grade": letter, "from": limit} for letter, limit in zip(letters, froms)]
