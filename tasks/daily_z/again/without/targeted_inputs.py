"""Targeted inputs for daily_z: day edges, offsets, gaps, zero totals, equal totals, short baselines, events around the range."""
from datetime import date, datetime, timedelta

OFFSETS = [0, 0, 60, 120, 330, 345, 540, 570, 765, 840, -30, -60, -210, -300, -480, -570, -720, 30]
STARTS = [(2024, 2, 20), (2023, 2, 20), (2000, 2, 22), (2024, 3, 3), (2025, 3, 2), (2024, 10, 28), (2025, 10, 27), (2024, 12, 20),
          (2020, 12, 22), (2000, 1, 1), (2099, 12, 1)]


def generate(rng):
    """One input. `rng` is a random.Random."""
    lookback = rng.randint(2, 7) if rng.random() < 0.88 else rng.randint(8, 60)
    count = rng.choices([rng.randint(12, 26), rng.randint(1, 4), rng.randint(60, 100)], [88, 5, 7])[0]
    if rng.random() < 0.45:
        first = date(*rng.choice(STARTS)) + timedelta(days=rng.randint(0, 6))
    else:
        first = date(2001, 1, 1) + timedelta(days=rng.randint(0, 35600))
    last = min(first + timedelta(days=count - 1), date(2099, 12, 31))
    top = 100 if rng.random() < 0.15 else rng.choice([10, 30, 50])

    totals = _totals(rng, lookback, (last - first).days + 1 + lookback + 4, top)
    edges = (2, 3, len(totals) - 2, len(totals) - 1)  # around the first baseline day, last_day, and the day after it
    events = []
    for i, total in enumerate(totals):
        if total is None and i in edges and rng.random() < 0.8:
            total = rng.randint(-top, top)
        if total is not None:
            events += _events(rng, first + timedelta(days=i - lookback - 3), total)
    rng.shuffle(events)
    return {"events": events[:100], "first_day": first.isoformat(), "last_day": last.isoformat(), "lookback": lookback}


def _totals(rng, lookback, length, top):
    """A total or None for each day, put together from short stretches."""
    totals = []
    while len(totals) < length:
        kind = rng.choices(["plain", "gap", "zero", "flat", "pair"], [6, 2, 2, 2, 2])[0]
        c, a = rng.randint(-top // 2, top // 2), rng.randint(1, max(1, top // 2))
        if kind == "plain":
            totals += [rng.randint(-top, top) if rng.random() < 0.85 else None for _ in range(rng.randint(2, 6))]
        elif kind == "gap":
            totals += [None] * rng.randint(1, min(lookback + 1, 8))
        elif kind == "zero":
            totals += [0]
        elif kind == "flat":  # equal totals for a whole baseline, then the same total or another
            totals += [c if rng.random() < 0.8 else None for _ in range(min(lookback, 8))] + [c, c + a]
        else:  # two totals after a gap, then their mean
            totals += [None] * min(lookback - 2, 6) + [c - a, c + a, c]
    return totals[:length]


def _events(rng, day, total):
    """Events with this total on this UTC day."""
    values = [total]
    if total % 2 == 0 and rng.random() < 0.25:
        values = [total // 2] * 2
    elif rng.random() < 0.35 or total == 0 and rng.random() < 0.7:
        part = rng.randint(1, 40) * rng.choice([-1, 1])
        if abs(total - part) <= 100:
            values = [part, total - part]
    if rng.random() < 0.4:
        ats = [_at(rng, day)] * len(values)
    else:
        ats = [_at(rng, day) for _ in values]
    return [{"at": at, "value": value} for at, value in zip(ats, values) if at]


def _at(rng, day):
    """A time on this UTC day, mostly near one of its ends, or None if it can't be written in the years 2000 to 2099."""
    second = rng.choice([0, 86399, rng.randint(0, 1799), rng.randint(84600, 86399), rng.randint(0, 14400),
                         rng.randint(64800, 86399), rng.randint(0, 86399)])
    utc = datetime(day.year, day.month, day.day) + timedelta(seconds=second)
    for _ in range(20):
        offset = rng.choice(OFFSETS)
        local = utc + timedelta(minutes=offset)
        if 2000 <= local.year <= 2099:
            zone = "Z" if offset == 0 and rng.random() < 0.7 else f"{'-' if offset < 0 else '+'}{abs(offset) // 60:02}:{abs(offset) % 60:02}"
            return local.isoformat() + zone
    return None
