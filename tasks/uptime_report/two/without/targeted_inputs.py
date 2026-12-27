"""Inputs at the limits that spec.md names: outages and windows with exact lengths and gaps, at month ends and on each other."""
from datetime import datetime, timedelta

EPOCH = datetime(2000, 1, 1)
DAY = 1440
NAMES = ["paris", "tokyo", "denver", "lima", "oslo", "rome", "cairo", "delhi", "quito", "accra", "a", "zz"]


def generate(rng):
    """One allowed input; every choice is made through `rng`."""
    year, month = rng.randint(2001, 2098), rng.choice([1, 2, 2, 3, 3, 10, 11, 12, rng.randint(1, 12)])
    if rng.random() < 0.6:
        year = rng.choice([2004, 2023, 2024, 2025, 2026, 2028])
    months = rng.choice([1, 1, 2, 2, 2, 3, 3, 4, rng.randint(5, 12)])
    edges = [_begin(year * 12 + month - 1 + i) for i in range(months + 1)]
    quorum = rng.choice([1, 1, 2, 2, 2, 3, 3, rng.randint(4, 6)])
    gap = rng.choice([0, 0, 1, 5, 10, 15, 30, rng.randint(2, 90), rng.randint(60, 300)])
    least = rng.choice([0, 1, 2, 5, 10, 30, rng.randint(3, 90), rng.randint(60, 300)])
    notice = rng.choice([0, 1, 24, 48, 72, rng.randint(1, 200)])

    anchors = [rng.choice(edges), rng.choice(edges[:-1])]
    anchors += [rng.randrange(edges[0], edges[-1]) for _ in range(rng.randint(1, 4))]
    anchors += [t for t in _clock_changes(edges) if rng.random() < 0.7][:2]
    reports, windows = [], []
    for anchor in anchors:
        new = (_mess if rng.random() < 0.3 else _outage)(rng, anchor, quorum, gap, least)
        if len(reports) + len(new) > 36:
            continue
        reports += new
        if rng.random() < 0.6 and len(windows) < 10:
            low, high = min(r[1] for r in new), max(r[2] for r in new)
            windows += _windows(rng, low, high, notice * 60)
    if rng.random() < 0.3:
        at = rng.choice(edges) - rng.randint(0, 600)
        windows += _windows(rng, at, at + rng.randint(300, 3000), notice * 60)
    total = sum(end - start for start, end, _ in windows)
    allowance = rng.choice([0, rng.randint(1, 60), rng.randint(0, total), rng.randint(0, total), total // 2, total,
                            total + rng.randint(1, 200), total + rng.randint(1, 200), 50_000, 50_000])
    rng.shuffle(reports)
    rng.shuffle(windows)
    return {
        "first_month": f"{year}-{month:02}",
        "months": months,
        "reports": [{"probe": p, "start": _text(a), "end": _text(b)} for p, a, b in reports],
        "quorum": quorum,
        "join_gap": gap,
        "min_length": least,
        "maintenance": [{"start": _text(a), "end": _text(b), "announced": _text(c)} for a, b, c in windows],
        "notice": notice,
        "allowance": min(allowance, 50_000),
    }


def _begin(number):
    return (datetime(number // 12, number % 12 + 1, 1) - EPOCH).days * DAY


def _text(minute):
    return (EPOCH + timedelta(minutes=minute)).strftime("%Y-%m-%d %H:%M")


def _clock_changes(edges):
    """Early on the Sundays on which clocks change in some places."""
    found = []
    for edge in edges[:-1]:
        first = EPOCH + timedelta(minutes=edge)
        sunday = (6 - first.weekday()) % 7
        if first.month == 3:
            found.append(edge + (sunday + 7) * DAY + 120)
        if first.month == 11:
            found.append(edge + sunday * DAY + 90)
    return found


def _outage(rng, anchor, quorum, gap, least):
    """One to three stretches with lengths and gaps at the limits; `anchor` lies in or next to them."""
    pieces, at = [], 0
    for _ in range(rng.choice([1, 1, 2, 2, 3])):
        length = max(1, rng.choice([1, least // 2, (least - gap + 1) // 2, least - 1, least, least, least + 1,
                                    rng.choice([54, 108, 252, 279]), rng.randint(1, 400)]))
        pieces.append((at, at + length - 1))
        at += length + max(0, rng.choice([gap - 1, gap, gap, gap + 1, gap + 1, gap + 2, 0]))
    last = pieces[-1][1]
    shift = anchor - rng.choice([0, last, last + 1, rng.randint(0, last), rng.randint(0, last)])
    names = rng.sample(NAMES, quorum + 1)
    reports = []
    for name in names[:quorum - 1]:
        before, after = rng.choice([0, rng.randint(0, 40)]), rng.choice([0, rng.randint(0, 40)])
        reports.append((name, shift - before, shift + last + after))
    if quorum > 1 and rng.random() < 0.5:
        a = rng.randint(0, last)
        reports.append((names[0], shift + a, shift + rng.randint(a, last)))
    for a, b in pieces:
        if b > a and rng.random() < 0.3:
            cut = rng.randrange(a, b)
            reports += [(names[-2], shift + a, shift + cut), (names[-1], shift + cut + 1, shift + b)]
        else:
            reports.append((rng.choice(names[-2:]), shift + a, shift + b))
    return reports


def _mess(rng, anchor, quorum, gap, least):
    """Reports of a few probes that overlap in any way."""
    names = rng.sample(NAMES, quorum + rng.randint(0, 2))
    width = 2 * (gap + least) + 60
    reports = []
    for _ in range(quorum * 2 + rng.randint(0, 3)):
        start = anchor + rng.randint(-width, width) // 2
        reports.append((rng.choice(names), start, start + rng.randint(0, width)))
    return reports


def _windows(rng, low, high, lead):
    """One to three windows on or around the minutes from low to high; some touch or overlap."""
    windows = []
    start = low + rng.choice([0, 0, 1, -rng.randint(1, 120), rng.randint(0, high - low)])
    for _ in range(rng.choice([1, 1, 2, 3])):
        end = max(start + 1, rng.choice([high, high, high + 1, high + rng.randint(1, 120), start + rng.randint(1, 240)]))
        end = min(end, start + 7 * DAY)
        ahead = max(0, lead + rng.choice([0, 0, 0, 1, -1, -1, rng.randint(0, 5000), -rng.randint(0, lead)]))
        windows.append((start, end, start - ahead))
        start = rng.choice([end, start, rng.randint(start, end), end + rng.randint(1, 90)])
    return windows
