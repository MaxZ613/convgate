"""Targeted inputs for uptime_report: small scenes around the limits of the rules, several in each input."""
from datetime import datetime, timedelta

ORIGIN = datetime(2000, 1, 1)
END = (datetime(2099, 12, 31) - ORIGIN).days * 1440 + 1440
WEEK = 7 * 1440
NAMES = ["a", "ab", "b", "ba", "oslo", "rome", "cairo", "lima", "paris", "tokyo", "denver", "abcdefghijkl"]


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    return _exact_shares(rng) if rng.random() < 0.08 else _scenes(rng)


def _text(minute):
    return (ORIGIN + timedelta(minutes=minute)).strftime("%Y-%m-%d %H:%M")


def _edges(year, month, months):
    """The first minute of every month of the report, and the first one after it."""
    edges = []
    for k in range(months + 1):
        y, m = divmod(year * 12 + month - 1 + k, 12)
        edges.append((datetime(y, m + 1, 1) - ORIGIN).days * 1440)
    return edges


def _first_month(rng, months):
    kind = rng.random()
    if kind < 0.04:
        return 2000, 1
    if kind < 0.08:
        return divmod(2100 * 12 - months, 12)[0], (2100 * 12 - months) % 12 + 1
    year = rng.choice([2000, 2023, 2024, 2025, 2026, 2028, 2096, rng.randint(2001, 2098)])
    return year, rng.choice([1, 2, 2, 3, 10, 11, 12, 12, rng.randint(1, 12)])


def _exact_shares(rng):
    """One incident a month whose share of the month is a whole number of thousandths of a percent."""
    months = rng.randint(1, 3)
    year, month = _first_month(rng, months)
    edges = _edges(year, month, months)
    reports = []
    for first, last in zip(edges, edges[1:]):
        unit = {28: 252, 29: 261, 30: 54, 31: 279}[(last - first) // 1440]
        length = unit * rng.randint(1, 10_000 // unit)
        start = rng.randint(first, last - length)
        reports.append(_report(rng.choice(NAMES), start, start + length - 1))
    return {"first_month": f"{year}-{month:02}", "months": months, "reports": reports, "quorum": 1,
            "join_gap": rng.randint(0, 5), "min_length": rng.choice([0, 1, 54]), "maintenance": [],
            "notice": rng.randint(0, 48), "allowance": rng.randint(0, 500)}


def _report(probe, start, end):
    return {"probe": probe, "start": _text(start), "end": _text(end)}


def _scenes(rng):
    months = rng.choice([1, 2, 2, 2, 3, 3, 3, 4, 12 if rng.random() < 0.2 else 2])
    year, month = _first_month(rng, months)
    edges = _edges(year, month, months)
    quorum = rng.choice([1, 2, 2, 2, 3, 3, rng.randint(4, 10) if rng.random() < 0.3 else 2])
    gap = rng.choice([0, 1, 2, 5, 10, rng.randint(3, 60), 60, rng.randint(60, 1440) if rng.random() < 0.3 else 7])
    shortest = rng.choice([0, 1, 2, gap, gap + 3, gap + rng.randint(4, 40), rng.randint(5, 60),
                           rng.randint(60, 1440) if rng.random() < 0.3 else 15])
    shortest = min(shortest, 1440)
    notice = rng.choice([0, 1, 2, 24, 48, 72, rng.randint(1, 720)])
    names = rng.sample(NAMES, min(len(NAMES), quorum + rng.randint(1, 2)))
    reports, windows = [], []

    def down(first, last):
        """`quorum` probes that share exactly the minutes from first to last."""
        if len(reports) + quorum + 1 > 34:
            return
        probes = rng.sample(names, quorum)
        for place, probe in enumerate(probes):
            before = rng.randint(1, 20) if place and rng.random() < 0.3 else 0
            after = rng.randint(1, 20) if place and not before and rng.random() < 0.3 else 0
            add(probe, first - before, last + after)
        if last > first and rng.random() < 0.2:  # one probe hands over to another
            probe, start, end = reports.pop()
            middle = rng.randint(first, last - 1)
            add(probe, start, middle)
            add(rng.choice([name for name in names if name not in probes]), middle + 1, end)

    def add(probe, first, last):
        first, last = max(first, 0), min(last, END - 1)
        if first <= last < first + WEEK:
            reports.append((probe, first, last))

    def window(start, end):
        start, end = max(start, 0), min(end, END - 1)
        if end <= start or end - start > WEEK or len(windows) >= 14:
            return
        lead = max(0, notice * 60 + rng.choice([0, 0, 0, 0, -1, -1, 1, 1440, -60 * notice, -notice * 30]))
        windows.append((start, end, max(0, start - lead)))

    enough = max(shortest, 1)
    for _ in range(rng.randint(3, 6)):
        at = _anchor(rng, edges, enough)
        kind = rng.choice(["one", "one", "short", "pair", "pair", "pair", "apart", "chain", "repeat", "cluster", "cluster"])
        end = at + enough - 1
        if kind == "one":
            end += rng.choice([0, 0, 1, rng.randint(0, 300)])
            down(at, end)
        elif kind == "short":
            end = at + max(1, enough - 1) - 1
            down(at, end)
        elif kind == "pair":  # exactly the limit between them, together often exactly long enough
            left = max(2, enough - gap) + rng.choice([0, 0, 1, -1, rng.randint(0, 30)])
            one = rng.randint(1, max(1, left - 1))
            end = at + one + gap + max(1, left - one) - 1
            down(at, at + one - 1)
            down(at + one + gap, end)
        elif kind == "apart":  # one minute more than the limit
            size = max(1, enough + rng.choice([0, 0, -1, 5]))
            end = at + 2 * size + gap
            down(at, at + size - 1)
            down(at + size + gap + 1, end)
        elif kind == "chain":
            end = at - gap - 1
            for _ in range(3):
                start = end + gap + 1
                end = start + rng.randint(0, 8)
                down(start, end)
        elif kind == "repeat":  # one probe more than once at the same time
            end += rng.randint(0, 30)
            for probe in rng.sample(names, max(1, quorum - 1)):
                add(probe, at, end)
            add(reports[-1][0], at + rng.randint(0, 3), end + rng.randint(0, 5))
        else:
            wide = rng.choice([30, 60, 200])
            end = at + wide
            for _ in range(min(rng.randint(3, 8), 36 - len(reports))):
                start = at + rng.randint(0, wide)
                add(rng.choice(names), start, start + rng.choice([0, rng.randint(0, 10), rng.randint(0, wide)]))
        if rng.random() < 0.65:
            _maintain(rng, window, at, end)
    if rng.random() < 0.5:
        start = rng.randint(edges[0], edges[-1] - 700)
        window(start, start + rng.randint(1, 600))
    if rng.random() < 0.25:  # a window over a month's end
        edge = rng.choice(edges)
        window(edge - rng.randint(1, 300), edge + rng.randint(1, 300))
    allowance = _allowance(rng, edges, windows)
    if rng.random() < 0.06:  # a whole month, or nearly
        k = rng.randrange(months)
        start, stop, allowance = edges[k], edges[k + 1] - rng.choice([0, 0, 0, 1]), 50_000
        while start < stop:
            end = min(start + WEEK, stop)
            windows.append((start, end, max(0, start - notice * 60)))
            start = end
    rng.shuffle(reports)
    rng.shuffle(windows)
    return {
        "first_month": f"{year}-{month:02}", "months": months,
        "reports": [_report(*report) for report in reports],
        "quorum": quorum, "join_gap": gap, "min_length": shortest,
        "maintenance": [{"start": _text(a), "end": _text(b), "announced": _text(c)}
                        for a, b, c in windows if b < END],
        "notice": notice, "allowance": allowance,
    }


def _anchor(rng, edges, enough):
    """Where a scene starts: on, before or after the start of a month, or anywhere."""
    if rng.random() < 0.35:
        edge = rng.choice(edges)
        return max(0, edge + rng.choice([0, -1, -enough, 1 - enough, -rng.randint(1, enough + 5), rng.randint(0, 5)]))
    return rng.randint(edges[0], edges[-1] - 3000)


def _maintain(rng, window, at, end):
    """One or two windows on a scene that lasts from `at` to `end`."""
    kind = rng.choice(["all", "inside", "inside", "start", "end", "around", "two"])
    a, b = sorted((rng.randint(at, end), rng.randint(at, end)))
    if kind == "all":
        window(at, end + 1)
    elif kind == "inside":
        window(a, max(b, a + 1))
    elif kind == "start":
        window(at - rng.randint(0, 60), max(b, at + 1))
    elif kind == "end":
        window(a, end + rng.randint(0, 60))
    elif kind == "around":
        window(at - rng.randint(1, 90), end + rng.randint(2, 90))
    else:  # touching or overlapping
        window(at - rng.randint(0, 30), b + 1)
        window(b + 1 - rng.choice([0, rng.randint(0, 20)]), end + rng.randint(2, 30))


def _allowance(rng, edges, windows):
    """Enough for everything, or a number that runs out within the windows of some month."""
    if rng.random() < 0.45 or not windows:
        return rng.choice([1000, 5000, 50_000])
    k = rng.randrange(len(edges) - 1)
    total = sum(max(0, min(b, edges[k + 1]) - max(a, edges[k])) for a, b, _ in windows)
    return min(50_000, rng.choice([0, 1, total, max(0, total - 1), rng.randint(0, total), rng.randint(0, total),
                                   rng.randint(0, total)]))
