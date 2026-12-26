"""Targeted inputs: dense days at UTC day edges, with gaps, flat stretches, zero totals and short baselines."""
from datetime import date, timedelta

DAY = 24 * 3600
STARTS = ["2024-02-20", "2023-02-20", "2023-12-20", "2024-12-22", "2024-03-22", "2100-01-01", "2000-01-01", "2000-02-20"]
OFFSETS = [0, 14 * 60, 13 * 60, 330, 345, 60, 30, 1, -12 * 60, -11 * 60, -210, -5 * 60, -60, -30, -1]


def generate(rng):
    """One input. `rng` is a random.Random."""
    kind = rng.random()
    if kind < 0.02:
        lookback, before, length = rng.randint(2, 60), 0, 0
    elif kind < 0.10:
        lookback, before, length = rng.choice([14, 28, 30, 45, 59, 60]), rng.randint(20, 62), rng.choice([20, 35, 60, 100])
    else:
        lookback = rng.choice([2, 2, 3, 3, 3, 4, 4, 5, 6, 7])
        before, length = lookback + 2, rng.choice([1, 8, 11, 13, 14, 15, 16, 18])
    totals = _totals(rng, lookback, before + length + 2, 0.55 if kind < 0.10 else 0.8) if length else []

    first = _first(rng, before, length)
    wide = rng.random() < 0.2
    events = []
    for n, total in enumerate(totals):
        day = first + timedelta(days=n - before)
        if total is not None and date(1999, 12, 31) <= day <= date(2100, 1, 1):
            room = 100 - len(events) - (len(totals) - n)
            events += _events(rng, day, total * (rng.randint(2, 7) if wide else 1), room)
    rng.shuffle(events)
    last = first + timedelta(days=max(length, 1) - 1)
    return {"events": events[:100], "first_day": first.isoformat(), "last_day": last.isoformat(), "lookback": lookback}


def _first(rng, before, length):
    """A first day, often such that a month, a leap day or a year ends within the input."""
    if rng.random() < 0.3:
        return date(2001, 3, 10) + timedelta(days=rng.randint(0, 35000))
    start = rng.choice(STARTS)
    if start == "2100-01-01":
        return date(2099, 12, 31) - timedelta(days=max(length, 1) - 1 + rng.randint(0, 3))
    if start == "2000-01-01":
        return date(2000, 1, 1) + timedelta(days=max(0, before + rng.randint(-1, 3)))
    return date.fromisoformat(start) + timedelta(days=rng.randint(0, 9))


def _totals(rng, lookback, size, density):
    """One total per day, or None for a day without events, put together from stretches of different kinds."""
    totals = [rng.randint(-12, 12) if rng.random() < density else None for _ in range(min(lookback, 7) + 3)]
    while len(totals) < size:
        kind = rng.choice(["any", "any", "flat", "gap", "mean"])
        if kind == "flat":
            level = rng.choice([0, 0, 4, -3, rng.randint(-12, 12)])
            totals += [level if rng.random() < 0.85 else None for _ in range(min(lookback, 7))]
            totals += rng.choice([[level, level + rng.choice([-5, 1, 6])], [level + rng.choice([-4, 2, 7])]])
        elif kind == "gap":
            level = rng.randint(-9, 9)
            totals += [None] * (min(lookback, 5) - rng.randint(0, 1))
            totals += [level, rng.choice([level, level + 3]), level + rng.choice([-4, 2, 5]), rng.randint(-12, 12)]
        elif kind == "mean":
            known = [t for t in totals[-lookback:] if t is not None]
            totals.append(sum(known) // len(known) if known else 0)
        else:
            totals += [rng.choice([0, rng.randint(-12, 12), rng.randint(-12, 12)]) if rng.random() < density else None
                       for _ in range(rng.randint(2, 5))]
    return totals[:size]


def _events(rng, day, total, room):
    """Events of one UTC day with this total, some at the very same time and some the same altogether."""
    kind = rng.random()
    part = rng.randint(-9, 9)
    if kind < 0.5 or room < 3:
        values = [total] if abs(total) <= 100 else [total // 2, total - total // 2]
    elif kind < 0.7:
        values = [part, part, total - 2 * part]
    else:
        values = [part, total - part]
    if any(abs(v) > 100 for v in values):
        values = [total // 2, total - total // 2]
    at = _at(rng, day)
    together = rng.random() < 0.6
    return [{"at": at if together else _at(rng, day), "value": v} for v in values]


def _at(rng, day):
    """A time on this UTC day, mostly near its edges and mostly with another local date."""
    second = rng.choice([0, 0, 1, rng.randint(0, 3600), DAY - 1, DAY - 1, DAY - 60, rng.randint(DAY - 7200, DAY - 1),
                         rng.randint(0, DAY - 1)])
    options = OFFSETS + [rng.randint(-720, 840) for _ in range(3)]
    fits = [o for o in options if 2000 <= (day + timedelta(days=(second + 60 * o) // DAY)).year <= 2099]
    if not fits:  # only for a day just outside the years 2000 to 2099
        second, fits = (0, [-720]) if day.year > 2099 else (DAY - 1, [840])
    crossing = [o for o in fits if not 0 <= second + 60 * o < DAY]
    offset = rng.choice(crossing if crossing and rng.random() < 0.7 else fits)
    shift, local = divmod(second + 60 * offset, DAY)
    zone = "Z" if offset == 0 else f"{'+' if offset > 0 else '-'}{abs(offset) // 60:02}:{abs(offset) % 60:02}"
    return f"{day + timedelta(days=shift)}T{local // 3600:02}:{local // 60 % 60:02}:{local % 60:02}{zone}"
