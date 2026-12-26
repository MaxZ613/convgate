"""Small inputs whose shifts sit on the edges named in spec.md: midnights, 22:00, 06:00, weeks, holidays, breaks, limits."""
from datetime import datetime, timedelta

DAY = 1440
IDS = ["a", "a1", "ab", "abc", "b", "b2", "b10", "7", "10", "9z", "z", "z0", "kim", "kim2", "0"]
OFFSETS = ["+00:00", "+14:00", "-12:00", "+05:30", "-03:30", "-09:30", "+12:45", "-05:00", "+02:00", "-08:00", "+09:00", "-00:30"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    large = rng.random() < 0.04
    sunday = _sunday(rng)
    offset = rng.choice(OFFSETS)
    rules = {
        "break_after": rng.choice([60, 90, 240, 360, 480, rng.randint(60, 600), rng.randint(60, 1440)]),
        "break_minutes": rng.choice([0, 1, 15, 30, 45, 60, rng.randint(1, 60), rng.randint(20, 60)]),
        "weekly_limit": 0,
        **_percents(rng),
    }
    count = rng.randint(6, 12) if large else rng.choice([1, 2, 2, 3, 3, 4])
    employees = [{"id": name, "rate": _rate(rng)} for name in rng.sample(IDS, count)]
    worked = {}
    for employee in employees:
        if rng.random() > 0.08:
            worked[employee["id"]] = _shifts(rng, rules, rng.randint(3, 8))
    rules["weekly_limit"] = _limit(rng, rules, list(worked.values()))

    days = {minute // DAY for spans in worked.values() for span in spans for minute in span}
    holidays = set()
    if rng.random() < 0.7:
        likely = sorted(days | {-1, 0})
        holidays = set(rng.sample(likely, min(len(likely), rng.choice([1, 1, 2, 3]))))
        if rng.random() < 0.3:
            holidays.add(rng.randint(-20, 30))
    holidays = [(sunday + timedelta(days=day)).date().isoformat() for day in holidays]
    rng.shuffle(holidays)

    away = timedelta(hours=int(offset[1:3]), minutes=int(offset[4:])) * (-1 if offset[0] == "-" else 1)

    def utc(minute):
        return (sunday + timedelta(minutes=minute) - away).strftime("%Y-%m-%dT%H:%MZ")

    shifts = [{"employee": name, "start": utc(start), "end": utc(end)}
              for name, spans in worked.items() for start, end in spans]
    rng.shuffle(shifts)
    return {"site": {"utc_offset": offset, "holidays": holidays}, "rules": rules, "employees": employees, "shifts": shifts}


def _sunday(rng):
    """A Sunday; often the one next to a new year or the end of February."""
    year = rng.randint(2001, 2098)
    near = rng.choice([datetime(year, 1, 1), datetime(year, 3, 1), datetime(year, 1, 1) + timedelta(days=rng.randint(0, 364))])
    return near - timedelta(days=near.isoweekday() % 7)


def _percents(rng):
    names = ["night_percent", "overtime_percent", "holiday_percent"]
    low, middle, high = rng.choice([0, 1, 5, 10]), rng.randint(15, 60), rng.randint(61, 200)
    values = rng.choice([[low, middle, high], [low, middle, high], [middle, middle + 10, high], [low, low, high]])
    rng.shuffle(values)
    return dict(zip(names, values))


def _rate(rng):
    return rng.choice([3000, 9000, 15000, 1000, 1500, 2150, rng.randint(1, 60), rng.randint(1200, 6000), rng.randint(1, 20000)])


def _edge(rng, after):
    """The next or a later 00:00, 06:00 or 22:00, now and then a minute off."""
    day = after // DAY
    edges = [d * DAY + clock for d in (day, day + 1) for clock in (0, 360, 1320) if d * DAY + clock > after + 1]
    return rng.choice(edges[:3]) + rng.choice([0, 0, 0, -1, 1])


def _shifts(rng, rules, count):
    """Spans in minutes of site time, counted from the Sunday; they begin a few days before it."""
    limit, rest = rules["break_after"], rules["break_minutes"]
    spans, at = [], rng.randint(-3 * DAY, -DAY // 2)
    for _ in range(count):
        gap = rng.random()
        if gap < 0.45:
            at = _edge(rng, at)
        elif gap < 0.75:
            at += rng.randint(60, 1000)
        elif gap < 0.85:
            at += rng.randint(1, 5) * DAY
        kind = rng.random()
        if kind < 0.2:
            length = limit
        elif kind < 0.3:
            length = limit + rng.choice([1, max(rest, 1), rest + 1])
        elif kind < 0.5:
            length = _edge(rng, at) - at
        elif kind < 0.65:
            length = _edge(rng, at) - at + rng.randint(0, rest)
        elif kind < 0.85:
            length = rng.randint(1, 150)
        else:
            length = rng.randint(200, 900)
        end = at + max(1, min(length, DAY))
        spans.append((at, end))
        at = end
    return spans


def _limit(rng, rules, worked):
    """A weekly limit that a few shifts reach; often one that is met just where a shift stops."""
    kind = rng.random()
    if worked and kind < 0.3:
        spans = rng.choice(worked)
        total = 0
        for start, end in spans[:rng.randint(1, 3)]:
            total += end - start - (rules["break_minutes"] if end - start > rules["break_after"] else 0)
        return total + rng.choice([0, 0, -1, 1])
    if kind < 0.85:
        return rng.randint(30, 900)
    return rng.choice([0, 1, 2400, 10080, rng.randint(900, 2700)])
