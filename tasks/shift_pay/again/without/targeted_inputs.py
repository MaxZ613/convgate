"""Inputs aimed at the rules of spec.md: edges of nights, days, weeks and holidays, breaks, limits and half cents."""
from datetime import date, datetime, timedelta

SUNDAY = datetime(2000, 1, 2)  # minute 0 of the times below, which are site time
DAY, WEEK = 1440, 10080
OFFSETS = ["-12:00", "-09:30", "-05:00", "-03:30", "-00:30", "+00:00", "+01:00", "+05:45", "+09:30", "+14:00"]
WEEKS = [date(2000, 2, 27), date(2004, 2, 29), date(2023, 12, 31), date(2024, 2, 25), date(2024, 12, 29), date(2026, 12, 27)]
IDS = ["a", "ab", "a1", "b", "z", "0", "9", "10", "1", "1a", "007", "ana", "anna", "ben", "zoe9", "b2", "b10"]
LETTERS = "abcdefghijklmnopqrstuvwxyz0123456789"


def generate(rng):
    """One input. `rng` is a random.Random."""
    big = rng.random() < 0.05
    if rng.random() < 0.6:
        first = rng.choice(WEEKS)
    else:
        first = date(2000, 1, 9) + timedelta(weeks=rng.randint(0, 5200))
    base = (first - SUNDAY.date()).days * DAY
    after = rng.choice([60, 240, 300, 360, 480, rng.randint(60, 700), rng.randint(60, 700)])
    pause = rng.choice([1, 15, 30, 45, 60, 60, rng.randint(1, 60), 0 if rng.random() < 0.3 else 30])

    count = rng.randint(10, 20) if big else rng.choice([1, 2, 2, 3, 3])
    names = rng.sample(IDS, min(count, len(IDS)))
    while len(names) < count:
        name = "".join(rng.choice(LETTERS) for _ in range(rng.randint(2, 20)))
        if name not in names:
            names.append(name)
    work = {name: _work(rng, base, after, pause, 5 if big else 6) for name in names}
    if count > 2 and rng.random() < 0.3:
        work[rng.choice(names)] = []
    if rng.random() < 0.01:
        work = {name: [] for name in names}

    paid = {name: [(start, end - pause if end - start > after else end) for start, end in spans]
            for name, spans in work.items()}
    days = sorted({minute // DAY for spans in work.values() for start, end in spans for minute in (start, end - 1)})
    holidays = set()
    if days and rng.random() < 0.8:
        for _ in range(rng.choice([1, 1, 2, 3])):
            holidays.add(rng.choice(days) + rng.choice([0, 0, 0, 0, -1, 1]))

    offset = rng.choice(OFFSETS)
    if rng.random() < 0.3:
        offset = f"{rng.choice('+-')}{rng.randint(1, 11):02}:{rng.randint(0, 59):02}"
    minutes = (int(offset[1:3]) * 60 + int(offset[4:])) * (-1 if offset[0] == "-" else 1)
    shifts = [{"employee": name, "start": _write(start - minutes), "end": _write(end - minutes)}
              for name, spans in work.items() for start, end in spans]
    rng.shuffle(shifts)
    dates = [(SUNDAY + timedelta(days=day)).date().isoformat() for day in holidays]
    rng.shuffle(dates)
    night, overtime, holiday = _percents(rng)
    return {
        "site": {"utc_offset": offset, "holidays": dates},
        "rules": {"break_after": after, "break_minutes": pause, "weekly_limit": _limit(rng, paid, holidays),
                  "night_percent": night, "overtime_percent": overtime, "holiday_percent": holiday},
        "employees": [{"id": name, "rate": _rate(rng)} for name in names],
        "shifts": shifts,
    }


def _work(rng, base, after, pause, most):
    """The shifts of one employee, as (start, end)."""
    spans = []
    at = base + rng.choice([0, 0, 1, 2, 3, 4]) * DAY + rng.choice([-120, -1, 0, 0, 1, 359, 360, 1319, 1320, rng.randint(0, 1439)])
    for _ in range(rng.randint(2, most)):
        kind = rng.randint(0, 9)
        if kind <= 1:
            length = after
        elif kind == 2:
            length = after + 1
        elif kind <= 5:
            edge = _edge(rng, at + rng.randint(30, 900)) + rng.choice([-1, 0, 0, 1])
            length = edge - at + rng.choice([0, pause, pause, rng.randint(0, pause)])
        elif kind == 6:
            length = rng.randint(1, 90)
        elif kind == 7:
            length = rng.choice([DAY, rng.randint(720, DAY)])
        else:
            length = rng.randint(120, 720)
        left = WEEK - at % WEEK
        if left < DAY - 60 and rng.random() < 0.4:
            length = left + rng.choice([0, 1, pause, pause, rng.randint(0, 60)])
        end = at + min(max(length, 1), DAY)
        spans.append((at, end))
        step = rng.randint(0, 9)
        if step <= 1:
            at = end
        elif step <= 5:
            at = max(end, _edge(rng, end + rng.randint(60, 1500)) + rng.choice([-30, -1, 0, 0, 1]))
        elif step == 6:
            week = end - end % WEEK + WEEK
            at = max(end, week - rng.choice([0, 1, 30, 200, 400]))
        else:
            at = end + rng.randint(60, 1400)
    return spans


def _edge(rng, minute):
    """The first 06:00, 22:00 or midnight from this minute on."""
    clock = rng.choice([0, 360, 1320])
    return minute + (clock - minute) % DAY


def _limit(rng, paid, holidays):
    totals = {}
    for name, spans in paid.items():
        for start, end in spans:
            while start < end:
                stop = min(end, start - start % DAY + DAY)
                if start // DAY not in holidays:
                    totals.setdefault((name, start // WEEK), []).append(stop - start)
                start = stop
    pick = rng.random()
    if not totals or pick < 0.04:
        return rng.choice([0, 0, 1, 10080, 2400])
    parts = rng.choice(sorted(totals.values(), key=sum)[-3:])
    total = sum(parts)
    if pick < 0.24:
        return min(total, 10080)
    if pick < 0.36:
        return min(max(total + rng.choice([-1, -1, 1]), 0), 10080)
    if pick < 0.5:
        return sum(parts[:rng.randint(1, len(parts))])
    return int(total * rng.uniform(0.15, 0.95))


def _percents(rng):
    pick = rng.random()
    if pick < 0.7:
        values = rng.sample([5, 15, 25, 35, 50, 55, 75, 100, 125, 150, 200], 3)
        return sorted(values) if rng.random() < 0.3 else values
    if pick < 0.85:
        return [rng.randint(0, 200) for _ in range(3)]
    values = [rng.choice([25, 50, 75]), 0, rng.choice([25, 50, 100])]
    rng.shuffle(values)
    return values


def _rate(rng):
    pick = rng.random()
    if pick < 0.5:
        return 600 * rng.choice([1, 3, 5, 7, 9, 11, 21, 33])
    if pick < 0.65:
        return 6000 * rng.randint(1, 3)
    return rng.choice([rng.randint(1000, 7000), rng.randint(1000, 7000), rng.randint(7000, 20000), rng.randint(1, 200)])


def _write(minute):
    return (SUNDAY + timedelta(minutes=minute)).strftime("%Y-%m-%dT%H:%MZ")
