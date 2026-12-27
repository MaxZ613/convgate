"""Inputs around the rules of spec.md: day edges and offsets, gaps, totals of 0, equal totals, window edges, short baselines."""
from datetime import date, datetime, timedelta

OFFSETS = [0, 0, 60, -60, 330, 345, -210, -30, 30, 540, -480, -300, 840, -720, 765]


def generate(rng):
    """One input. `rng` is a random.Random."""
    shape = rng.random()
    if shape < 0.03:
        return _few(rng)
    if shape < 0.10:
        lookback, length, density = rng.randint(20, 60), rng.randint(5, 100), rng.uniform(0.1, 0.6)
    else:
        lookback, length, density = rng.randint(2, 8), rng.randint(5, 14), rng.uniform(0.55, 0.95)
    first = _first_day(rng)
    days = [day for day in range(-lookback - 2, length + 2) if rng.random() < density]
    days += [day for day in (-lookback - 1, -lookback, -1, 0) if day not in days and rng.random() < 0.7]
    wide = rng.choice([5, 20, 100])
    totals = {day: rng.randint(-wide, wide) for day in days}
    for day in days:
        if rng.random() < 0.12:
            totals[day] = 0
    if rng.random() < 0.4:  # a run of equal totals
        start, same = rng.randint(-lookback, length - 1), rng.choice([0, 7, rng.randint(-wide, wide)])
        for day in range(start, start + min(lookback, 8) + rng.randint(0, 1)):
            if day in totals:
                totals[day] = same
    events = []
    for day in rng.sample(days, len(days)):
        parts = _parts(rng, totals[day])
        if len(events) + len(parts) <= 100:
            at = _at(rng, first + timedelta(days=day))
            one_time = rng.random() < 0.5
            events += [{"at": at if one_time else _at(rng, first + timedelta(days=day)), "value": part} for part in parts]
    rng.shuffle(events)
    return _input(events, first, length, lookback)


def _few(rng):
    first, lookback = _first_day(rng), rng.randint(2, 5)
    events = [{"at": _at(rng, first + timedelta(days=rng.randint(-lookback, 2))), "value": rng.randint(-9, 9)}
              for _ in range(rng.randint(0, 4))]
    return _input(events, first, rng.randint(1, 3), lookback)


def _input(events, first, length, lookback):
    return {"events": events, "first_day": first.isoformat(),
            "last_day": (first + timedelta(days=length - 1)).isoformat(), "lookback": lookback}


def _first_day(rng):
    year = rng.randint(2001, 2098)
    if rng.random() < 0.5:
        month, day = rng.choice([(1, 1), (3, 1), (2, 27), (12, 28), (3, 29), (10, 30)])
        return date(rng.choice([year, 2024, 2028]), month, day)
    return date(year, 1, 1) + timedelta(days=rng.randint(0, 364))


def _parts(rng, total):
    kind = rng.random()
    if total and total % 2 == 0 and kind < 0.45:
        return [total // 2] * 2
    if kind < 0.6 or (total == 0 and kind < 0.8):
        part = rng.randint(max(-100, total - 100), min(100, total + 100))
        return [part, total - part]
    return [total]


def _at(rng, day):
    second = rng.choice([0, 86399, rng.randint(0, 3600), rng.randint(82800, 86399), rng.randint(0, 86399)])
    offset = rng.choice(OFFSETS)
    local = datetime(day.year, day.month, day.day) + timedelta(seconds=second, minutes=offset)
    zone = rng.choice(["Z", "Z", "+00:00"]) if offset == 0 else f"{'-' if offset < 0 else '+'}{abs(offset) // 60:02}:{abs(offset) % 60:02}"
    return local.isoformat() + zone
