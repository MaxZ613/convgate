"""Inputs aimed at the limits in spec.md. Times are whole minutes since 2000-01-01 00:00."""
from datetime import datetime, timedelta

ORIGIN = datetime(2000, 1, 1)
LIMIT = (datetime(2100, 1, 1) - ORIGIN).days * 1440
WEEK = 7 * 1440
PROBES = ["paris", "tokyo", "denver", "lima", "oslo", "rome", "cairo", "delhi", "quito", "seoul", "a", "abcdefghijkl"]


def _text(minute):
    return (ORIGIN + timedelta(minutes=minute)).strftime("%Y-%m-%d %H:%M")


def _begin(index):
    return (datetime(index // 12, index % 12 + 1, 1) - ORIGIN).days * 1440 if index < 2100 * 12 else LIMIT


def _around(rng, value, low=0, high=10**9):
    return min(high, max(low, value + rng.choice([-1, 0, 0, 1])))


class _Draft:
    def __init__(self, rng):
        self.rng, self.reports, self.windows = rng, [], []
        year = rng.choice([2000, 2023, 2024, 2024, 2025, 2025, 2026, 2028, 2099, rng.randint(2001, 2098)])
        month = rng.choice([1, 2, 2, 3, 4, 10, 11, 12, 12, rng.randint(1, 12)])
        self.months = rng.choice([1, 2, 2, 2, 3, 3, 3, 4, rng.randint(5, 12)])
        self.first = min(year * 12 + month - 1, 2100 * 12 - self.months)
        self.limits = [_begin(self.first + i) for i in range(self.months + 1)]
        self.quorum = rng.choice([1, 2, 2, 2, 3, 3, 4, rng.randint(1, 10)])
        self.gap = rng.choice([0, 0, 1, 5, 10, 15, 30, rng.randint(0, 120), rng.randint(0, 1440)])
        self.least = rng.choice([0, 1, 2, 5, 10, 20, 30, rng.randint(0, 120), rng.randint(0, 1440)])
        self.notice = rng.choice([0, 1, 24, 24, 48, 72, rng.randint(1, 100), 720])
        self.allowance = None

    def report(self, probe, first, last):
        """Both minutes included."""
        first, last = max(0, first), min(last, LIMIT - 1)
        if first <= last <= first + WEEK and len(self.reports) < 60:
            self.reports.append({"probe": probe, "start": _text(first), "end": _text(last)})

    def window(self, start, stop, valid=None):
        rng, notice = self.rng, self.notice * 60
        if valid is None:
            valid = rng.random() < 0.7
        if valid:
            lead = notice + rng.choice([0, 0, 0, 1, rng.randint(0, 600), rng.randint(0, 10_000)])
        else:
            lead = max(0, notice - rng.choice([1, 1, 60, rng.randint(1, 1440)]))
        if lead <= start < stop < LIMIT and stop - start <= WEEK and len(self.windows) < 30:
            self.windows.append({"start": _text(start), "end": _text(stop), "announced": _text(start - lead)})

    def stretch(self, first, last):
        """Bad from first to last, by quorum probes that begin or end there in different ways."""
        rng, quorum = self.rng, self.quorum
        probes = rng.sample(PROBES, quorum)
        way = rng.choice(["same", "staggered", "staggered", "relay", "pieces"])
        middle = rng.randint(first, last)
        for i, probe in enumerate(probes):
            early, late = (rng.randint(0, 15), rng.randint(0, 15)) if way == "staggered" else (0, 0)
            start = first - (early if i else 0)
            stop = last + (late if i != quorum - 1 else 0)
            if quorum == 1:
                start, stop = first, last
            if i == 0 and way == "relay" and middle < last:
                self.report(probe, start, middle)
                self.report(rng.choice([p for p in PROBES if p not in probes]), middle + 1, stop)
            elif i == 0 and way == "pieces" and middle < last:
                self.report(probe, start, middle)
                self.report(probe, rng.randint(start, middle + 1), stop)
            else:
                self.report(probe, start, stop)

    def scene(self, anchor):
        """A few stretches near the anchor. Returns the first and the last bad minute."""
        rng, gap, least = self.rng, self.gap, max(1, self.least)
        kind = rng.choice(["single", "single", "pair", "pair", "pair", "chain", "long", "few"])
        if kind == "pair":
            between = rng.choice([gap, gap, gap + 1, gap + 1, max(1, gap - 1)])
            total = max(between + 2, _around(rng, least)) if rng.random() < 0.5 else between + rng.randint(2, 90)
            one = rng.randint(1, total - between - 1)
            pieces = [(0, one), (one + between, total)]
        elif kind == "chain":
            pieces, at = [], 0
            for _ in range(3):
                size = rng.choice([rng.randint(1, 20), least, max(1, least - 1)])
                pieces.append((at, at + size))
                at += size + gap + rng.choice([0, 0, 1])
        elif kind == "long":
            pieces = [(0, rng.randint(600, 5000))]
        else:
            pieces = [(0, max(1, _around(rng, least)) if rng.random() < 0.6 else least + rng.randint(0, 200))]
        pieces = [(a, b) for a, b in pieces if a < b]
        length = pieces[-1][1]
        start = anchor - rng.choice([0, 1, length - 1, length, rng.randint(0, length), rng.randint(0, length)])
        if kind == "few":
            probes = rng.sample(PROBES, self.quorum)[1:]
            for probe in [*probes, *probes[:1]]:
                self.report(probe, start, start + length + rng.randint(0, 30))
        else:
            for a, b in pieces:
                self.stretch(start + a, start + b - 1)
        return start, start + length

    def cover(self, start, stop):
        """Windows around bad minutes."""
        rng = self.rng
        size = rng.randint(5, 300)
        inside = rng.randint(start, stop - 1)
        first, after = rng.choice([
            (start - size, start), (start - size, start + 1), (start - size, inside + 1), (start, stop),
            (start - size, stop + size), (inside, stop + size), (stop - 1, stop + size), (stop, stop + size),
            (inside, inside + rng.randint(1, 30))])
        after = min(after, first + WEEK)
        self.window(first, after)
        if rng.random() < 0.5:
            middle = rng.randint(first, after)
            self.window(*rng.choice([(middle, after + rng.randint(1, 120)), (after, after + rng.randint(1, 120)),
                                     (first, after), (middle, max(middle + 1, after - 1))]))

    def choose_allowance(self):
        rng, loads = self.rng, []
        for low, high in zip(self.limits, self.limits[1:]):
            minutes = set()
            for window in self.windows:
                start, stop, told = ((datetime.strptime(window[k], "%Y-%m-%d %H:%M") - ORIGIN) // timedelta(minutes=1)
                                     for k in ("start", "end", "announced"))
                if start - told >= self.notice * 60:
                    minutes.update(range(max(start, low), min(stop, high)))
            if minutes:
                loads.append(len(minutes))
        load = rng.choice(loads) if loads else 100
        return min(50_000, max(0, rng.choice([
            load, load - 1, load // 2, load // 2, rng.randint(1, load), sum(loads) // 2, 3 * load,
            rng.randint(10_000, 50_000), rng.randint(10_000, 50_000), 50_000, 0 if rng.random() < 0.3 else load // 3])))

    def result(self):
        self.rng.shuffle(self.reports)
        self.rng.shuffle(self.windows)
        return {
            "first_month": f"{self.first // 12}-{self.first % 12 + 1:02}", "months": self.months,
            "reports": self.reports, "quorum": self.quorum, "join_gap": self.gap, "min_length": self.least,
            "maintenance": self.windows, "notice": self.notice,
            "allowance": self.choose_allowance() if self.allowance is None else self.allowance,
        }


def generate(rng):
    draft = _Draft(rng)
    kind = rng.random()
    if kind < 0.12:
        return _even_shares(draft)
    if kind < 0.2:
        _little_down(draft)
        return draft.result()
    limits = draft.limits
    # Month limits first, then places inside the months.
    anchors = rng.sample(limits, min(len(limits), rng.randint(1, 3)))
    for _ in range(rng.randint(2, 5) if rng.random() < 0.9 else 12):
        i = rng.randrange(draft.months)
        anchors.append(rng.randrange(limits[i], limits[i + 1]))
    for i in range(draft.months):
        month = (draft.first + i) % 12 + 1
        if month in (3, 11) and rng.random() < 0.6:
            sunday = next(d for d in range(limits[i] // 1440, limits[i] // 1440 + 7) if (d + 5) % 7 == 6)
            anchors.append((sunday + (7 if month == 3 else 0)) * 1440 + rng.randint(60, 240))
    for anchor in anchors:
        start, stop = draft.scene(anchor)
        if rng.random() < 0.6 and stop > start:
            draft.cover(start, stop)
    if rng.random() < 0.5:
        limit = rng.choice(limits)
        draft.window(limit - rng.choice([1, 60, rng.randint(1, 600)]), limit + rng.choice([1, 60, rng.randint(1, 600)]))
    if rng.random() < 0.4:
        i = rng.randrange(draft.months)
        start = rng.randrange(limits[i], limits[i + 1])
        draft.window(start, start + rng.randint(1000, WEEK))
    if rng.random() < 0.1:
        _whole_month(draft)
    return draft.result()


def _whole_month(draft):
    """Windows over all minutes of one month, or all but a few."""
    rng = draft.rng
    i = rng.randrange(draft.months)
    start, stop = draft.limits[i], draft.limits[i + 1]
    draft.windows = draft.windows[:20]
    for at in range(start, stop, WEEK):
        draft.window(at, min(at + WEEK, stop), valid=True)
    draft.allowance = rng.choice([stop - start, 50_000, 50_000, stop - start - rng.randint(1, 100)])


def _even_shares(draft):
    """A service time of 40000 minutes and an even down time."""
    rng = draft.rng
    draft.gap, draft.allowance, draft.months = min(draft.gap, 60), 50_000, min(draft.months, 4)
    draft.limits = draft.limits[:draft.months + 1]
    for start, stop in zip(draft.limits, draft.limits[1:]):
        size = 2 * rng.randint((draft.least + 1) // 2 + 1, 2500)
        first = rng.randint(start + 8000, stop - 6000)
        draft.stretch(first, first + size - 1)
        draft.window(start + 100, start + 100 + stop - start - 40_000, valid=True)
    return draft.result()


def _little_down(draft):
    """Many months and a minute or two of down time."""
    rng = draft.rng
    draft.months = rng.randint(6, 12)
    draft.first = min(draft.first, 2100 * 12 - draft.months)
    draft.limits = [_begin(draft.first + i) for i in range(draft.months + 1)]
    draft.least = rng.randint(0, 1)
    at = rng.choice([rng.choice(draft.limits), rng.randrange(draft.limits[0], draft.limits[-1])])
    draft.stretch(at, at + rng.randint(0, 1))
