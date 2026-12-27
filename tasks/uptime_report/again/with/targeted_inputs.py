"""Inputs with stretches, gaps, windows, notice and allowance at the limits of spec.md, and at the ends of months."""
from datetime import datetime, timedelta

ORIGIN = datetime(2000, 1, 1)
LAST = (datetime(2100, 1, 1) - ORIGIN).days * 1440 - 1
WEEK = 7 * 1440
NAMES = ["paris", "tokyo", "denver", "lima", "oslo", "rome", "cairo", "a", "ab", "b", "singaporeans", "quito"]


def _text(minute):
    return (ORIGIN + timedelta(minutes=minute)).strftime("%Y-%m-%d %H:%M")


def _begin(index):
    """The first minute of a month, counted from January 2000."""
    return (datetime(2000 + index // 12, index % 12 + 1, 1) - ORIGIN).days * 1440 if index < 1200 else LAST + 1


def _clock_changes(year):
    march, november = datetime(year, 3, 8), datetime(year, 11, 1)
    return [(day + timedelta(days=(6 - day.weekday()) % 7, hours=2) - ORIGIN) // timedelta(minutes=1)
            for day in (march, november)]


class _Input:
    def __init__(self, rng):
        self.rng, self.reports, self.windows, self.spans = rng, [], [], []
        self.months = rng.choice([1, 2, 2, 2, 3, 3, 4]) if rng.random() < 0.96 else 12
        kind = rng.random()
        if kind < 0.12:
            first = rng.randint(0, 24) * 48 + rng.choice([0, 1])  # a leap year
        elif kind < 0.3:
            first = rng.randint(0, 98) * 12 + 11
        elif kind < 0.33:
            first = 1200 - self.months
        elif kind < 0.36:
            first = 0
        else:
            first = rng.randint(0, 1200 - self.months)
        self.first = min(first, 1200 - self.months)
        self.edges = [_begin(self.first + i) for i in range(self.months + 1)]
        self.quorum = rng.choice([1, 1, 2, 2, 2, 2, 3, 3, 4, rng.randint(5, 10)])
        self.gap = rng.choice([0, 1, 2, rng.randint(3, 30), rng.randint(3, 30), rng.randint(3, 30), rng.randint(31, 200)])
        self.least = rng.choice([0, 1, 2, rng.randint(3, 40), rng.randint(3, 40), rng.randint(3, 40), rng.randint(41, 200)])
        if rng.random() < 0.04:
            self.gap = rng.choice([1439, 1440])
        if rng.random() < 0.04:
            self.least = rng.choice([1439, 1440])
        self.notice = rng.choice([0, 1, 2, 24, 48, 72, rng.randint(1, 100), 720])

    def report(self, probe, start, end):
        start, end = max(0, start), min(LAST, end)
        if start <= end <= start + WEEK and len(self.reports) < 60:
            self.reports.append({"probe": probe, "start": _text(start), "end": _text(end)})

    def window(self, start, end, lead=None):
        rng, limit = self.rng, self.notice * 60
        start, end = max(0, start), min(LAST, end)
        if start >= end or end - start > WEEK or len(self.windows) >= 30:
            return
        if lead is None:
            lead = rng.choice([limit, limit, limit, limit + 1, limit + rng.randint(0, 3000), limit - 1, limit - 60])
        self.windows.append({"start": _text(start), "end": _text(end), "announced": _text(max(0, start - max(0, lead)))})
        self.spans.append((start, end))

    def stretch(self, start, end):
        """Reports that make the minutes from start to end bad, both included."""
        rng = self.rng
        names = rng.sample(NAMES, self.quorum + 1)
        spare = names.pop()
        for place, name in enumerate(names):
            before = rng.choice([0, 0, 1, rng.randint(1, 40)]) if place != 0 else 0
            after = rng.choice([0, 0, 1, rng.randint(1, 40)]) if place != len(names) - 1 else 0
            first, last = start - before, end + after
            if last > first and rng.random() < 0.25:
                cut = rng.randint(first, last - 1)
                self.report(name, first, cut)
                self.report(rng.choice([name, spare]), rng.choice([cut + 1, rng.randint(first, cut + 1)]), last)
            else:
                self.report(name, first, last)
        if rng.random() < 0.3:
            self.report(rng.choice(names), start - rng.randint(0, 20), end + rng.randint(0, 20))

    def incident(self, where):
        """One or more stretches around the limits, with maintenance on some of them."""
        rng, gap, least = self.rng, self.gap, max(1, self.least)
        kind = rng.random()
        if kind < 0.45:  # short pieces that reach the length together, or miss it by a minute
            whole = max(gap + 2, least + rng.choice([0, 0, 0, -1, 1, rng.randint(0, 30)]))
            one = rng.randint(1, whole - gap - 1)
            pieces = [(0, one - 1), (one + gap, whole - 1)]
        elif kind < 0.65:  # a minute too far apart
            sizes = [max(1, least + rng.choice([0, 0, -1, 3])) for _ in range(2)]
            pieces = [(0, sizes[0] - 1), (sizes[0] + gap + 1, sizes[0] + gap + sizes[1])]
        elif kind < 0.75:  # a chain
            pieces, at = [], 0
            for _ in range(3):
                size = rng.choice([1, max(1, least - 1), rng.randint(1, 20)])
                pieces.append((at, at + size - 1))
                at += size + gap + rng.choice([0, 0, 0, -1, 1])
                at = max(at, pieces[-1][1] + 1)
        else:
            pieces = [(0, max(1, least + rng.choice([0, 0, -1, 1, rng.randint(1, 300)])) - 1)]
        length = pieces[-1][1] + 1
        start = where - rng.choice([0, 1, length - 1, length, length // 2, rng.randint(0, length)])
        for first, last in pieces:
            self.stretch(start + first, start + last)
        self.cover(start, start + length)
        return start + length

    def cover(self, start, end):
        rng, middle = self.rng, self.rng.randint(start, end)
        kind = rng.random()
        if kind < 0.15:
            self.window(start - rng.randint(0, 30), end + rng.randint(0, 30))
        elif kind < 0.3:
            self.window(start - rng.randint(0, 30), middle)
        elif kind < 0.45:
            self.window(middle, end + rng.randint(0, 30))
        elif kind < 0.55:
            self.window(start + 1, end - 1)
        elif kind < 0.7:  # two windows that overlap or touch
            self.window(start - rng.randint(0, 30), middle)
            self.window(max(start, middle - rng.choice([0, 0, 1, 10])), end - rng.choice([0, 1, 5]))
        elif kind < 0.75:
            self.window(start - 20, start)
            self.window(end, end + 20)

    def places(self):
        """Moments a few days apart, many of them where a month begins."""
        rng, places = self.rng, []
        for month in range(self.months):
            begin, end = self.edges[month], self.edges[month + 1]
            if rng.random() < 0.7:
                places.append(begin)
            for change in _clock_changes(2000 + (self.first + month) // 12):
                if begin <= change < end and rng.random() < 0.5:
                    places.append(change)
            if self.months < 5:
                places += [begin + rng.randint(3, 25) * 1440 + rng.randint(0, 1439) for _ in range(rng.randint(1, 2))]
        if rng.random() < 0.6:
            places.append(self.edges[-1])
        rng.shuffle(places)
        return places

    def big(self):
        """Days of down time and of maintenance, spread unevenly over the months."""
        rng = self.rng
        for begin, end in zip(self.edges, self.edges[1:]):
            if rng.random() < 0.6 and self.months < 5:
                for at in rng.sample(range(0, 28, 7), rng.randint(1, 3)):
                    self.window(begin + at * 1440, begin + at * 1440 + rng.randint(3000, WEEK), self.notice * 60)
            if rng.random() < 0.6:
                at = rng.randint(begin, end - 1)
                self.stretch(at, at + rng.randint(1000, WEEK - 100))

    def full_month(self):
        """Maintenance during all of one month."""
        month = self.rng.randrange(self.months)
        at, end = self.edges[month], self.edges[month + 1]
        while at < end:
            self.window(at, min(end, at + WEEK), self.notice * 60)
            at += WEEK
        self.stretch(end - 200, end - 1 + self.rng.randint(0, 100))
        return end - self.edges[month]

    def limit(self):
        """An allowance near what the windows of one month take, or far from it."""
        rng = self.rng
        month = rng.randrange(self.months)
        begin, end = self.edges[month], self.edges[month + 1]
        inside = sum(max(0, min(b, end) - max(a, begin)) for a, b in self.spans)
        part = rng.randint(0, inside) if inside else rng.randint(0, 300)
        return min(50_000, max(0, rng.choice([part, part, inside, inside - 1, 0, 50_000, 50_000, 50_000, 50_000])))

    def data(self, allowance):
        self.rng.shuffle(self.reports)
        self.rng.shuffle(self.windows)
        return {"first_month": f"{2000 + self.first // 12}-{self.first % 12 + 1:02}", "months": self.months,
                "reports": self.reports, "quorum": self.quorum, "join_gap": self.gap, "min_length": self.least,
                "maintenance": self.windows, "notice": self.notice, "allowance": allowance}


def generate(rng):
    made, kind, allowance = _Input(rng), rng.random(), None
    if kind < 0.05:
        allowance = min(50_000, made.full_month() + rng.choice([0, 0, -1, 1, 5000]))
    elif kind < 0.2:
        made.big()
    elif kind < 0.27:  # down time that makes the availability come out even
        size = (made.edges[1] - made.edges[0]) // 1440
        step = {28: 252, 29: 261, 30: 54, 31: 279}[size]
        start = made.edges[0] + rng.randint(1, 15) * 1440
        made.stretch(start, start + step * rng.randint(1, 9000 // step) - 1)
        return made.data(rng.randint(0, 500))
    for where in made.places():
        if len(made.reports) + 3 * made.quorum + 3 > 45:
            break
        made.incident(where)
    if rng.random() < 0.4:  # a window over the end of a month, away from the rest or not
        edge = rng.choice(made.edges)
        made.window(edge - rng.randint(0, 90), edge + rng.randint(0, 90))
    if rng.random() < 0.2:  # the same days, a year away
        away = made.edges[0] + rng.choice([-366, 366]) * 1440 + rng.randint(0, 20000)
        if WEEK < away < LAST - WEEK:
            made.stretch(away, away + made.least + 30)
            made.window(away, away + 100)
    return made.data(made.limit() if allowance is None else allowance)
