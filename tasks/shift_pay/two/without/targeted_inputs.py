"""Inputs with work around midnights, week ends, night edges, break lengths, limits and half cents."""
from datetime import date

DAY = 1440
FIRST, LAST = date(2000, 1, 1).toordinal(), date(2099, 12, 31).toordinal()
OFFSETS = [0, 60, 120, 330, 345, 525, 540, 765, 840, -30, -60, -210, -300, -480, -570, -720]
IDS = ["a", "a1", "ab", "b", "b2", "b10", "10", "9", "2", "z", "0a", "ana", "anab", "emp1", "emp2", "emp10", "7", "x9",
       "x10", "k0", "zoe", "a0b1c2d3e4f5g6h7i8j9"]


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    large = rng.random() < 0.05
    offset = rng.choice(OFFSETS)
    if rng.random() < 0.2:
        offset = rng.randint(-720, 840)
    after = rng.choice([rng.randint(240, 540), rng.randint(240, 540), 360, 480, rng.randint(60, 240), rng.choice([60, 720, 1440])])
    unpaid = rng.choice([rng.randint(1, 60), rng.randint(15, 60), 30, 45, 60, 60, rng.choice([0, 1])])
    sunday = _sunday(rng)

    count = rng.randint(12, 20) if large else rng.choice([2, 3, 3, 4, 4, 5])
    employees = [{"id": name, "rate": _rate(rng)} for name in rng.sample(IDS, count)]
    spans = {}
    for employee in employees:
        wanted = rng.randint(3, 5) if large else rng.randint(3, 8)
        spans[employee["id"]] = _spans(rng, sunday, after, unpaid, wanted)
    if rng.random() < 0.3:
        spans[employees[-1]["id"]] = []

    shifts = [{"employee": name, "start": _write(start - offset), "end": _write(end - offset)}
              for name, worked in spans.items() for start, end in worked]
    shifts = shifts[:100]
    rng.shuffle(shifts)
    if rng.random() < 0.01:
        shifts = []
    rng.shuffle(employees)
    return {
        "site": {
            "utc_offset": f"{'-' if offset < 0 else '+'}{abs(offset) // 60:02}:{abs(offset) % 60:02}",
            "holidays": _holidays(rng, spans, sunday),
        },
        "rules": {
            "break_after": after,
            "break_minutes": unpaid,
            "weekly_limit": _limit(rng, spans, after, unpaid),
            **_percents(rng),
        },
        "employees": employees,
        "shifts": shifts,
    }


def _sunday(rng):
    """The Sunday, as a day number, around which the work lies."""
    kind = rng.random()
    if kind < 0.02:
        day = rng.choice([FIRST + 8, LAST - 13])
    elif kind < 0.3:
        day = date(rng.randint(2001, 2099), 1, 1).toordinal() + rng.randint(-1, 4)
    elif kind < 0.4:
        day = date(rng.choice([2004, 2024, 2028, 2096]), 3, 1).toordinal() + rng.randint(-1, 4)
    elif kind < 0.55:
        day = date(rng.randint(2001, 2098), rng.choice([3, 4, 10, 11]), rng.randint(1, 30)).toordinal()
    else:
        day = rng.randint(FIRST + 40, LAST - 40)
    return min(day - day % 7, LAST - 20)


def _rate(rng):
    return rng.choice([3000, 1000, 9000, 1500, 15000, 2010, 2190, 4530, rng.randint(1200, 6000), rng.randint(1200, 6000),
                       rng.randint(1, 20000), rng.choice([1, 7, 30, 20000])])


def _spans(rng, sunday, after, unpaid, wanted):
    """Shifts of one employee as (start, end) in site minutes, in order and without overlap."""
    at = (sunday - rng.choice([1, 2, 3, 4, 5])) * DAY + rng.choice([0, 360, 480, 540, 1320, rng.randint(0, 1439)])
    spans = []
    for n in range(wanted):
        kind = rng.random()
        if n == 0:
            start = at
        elif kind < 0.2:
            start = at
        elif kind < 0.65:
            start = _edge(rng, at + rng.choice([1, 300, 600]))
            start = max(at, start + rng.choice([0, 0, 0, -1, 1, -rng.randint(1, 300)]))
        elif kind < 0.75 and at < (sunday - 1) * DAY:
            start = (sunday - 1) * DAY + rng.randint(600, 1380)
        else:
            start = at + rng.randint(200, 1400)
        kind = rng.random()
        if kind < 0.3:
            length = after + rng.choice([0, 0, 1, 1, -1, unpaid])
        elif kind < 0.55:
            length = _edge(rng, start + rng.randint(1, 600)) - start + rng.choice([0, 0, unpaid, unpaid, unpaid // 2, 1, -1])
        elif kind < 0.62:
            length = rng.choice([1, 2, 1440, 1439])
        else:
            length = rng.randint(120, 780)
        end = start + max(1, min(length, DAY))
        if end >= LAST * DAY + 720:
            break
        spans.append((start, end))
        at = end
    return spans


def _edge(rng, minute):
    """The first 00:00, 06:00 or 22:00 from this minute on, or the first 00:00."""
    day = minute - minute % DAY
    clocks = rng.choice([(0,), (0, 360, 1320)])
    return min(day + shift + clock for shift in (0, DAY) for clock in clocks if day + shift + clock >= minute)


def _holidays(rng, spans, sunday):
    if rng.random() < 0.15:
        return []
    worked = sorted({minute // DAY for span in spans.values() for start, end in span for minute in (start, end - 1)})
    days = set(rng.sample(worked, min(len(worked), rng.choice([1, 1, 2, 3]))))
    if rng.random() < 0.3:
        days.add(sunday - rng.choice([0, 1]))
    if rng.random() < 0.3:
        days.add(sunday + rng.randint(-30, 30))
    days = [date.fromordinal(day).isoformat() for day in days if FIRST <= day <= LAST]
    days.sort()
    rng.shuffle(days)
    return days


def _limit(rng, spans, after, unpaid):
    kind = rng.random()
    if kind < 0.08:
        return rng.choice([0, 0, 1, 10080])
    if kind < 0.45:
        return rng.randint(200, 1800)
    worked = rng.choice([span for span in spans.values() if span])
    first = rng.randrange(len(worked))
    some = worked[first:first + rng.randint(1, 3)]
    total = sum(end - start - (unpaid if end - start > after else 0) for start, end in some)
    return max(0, min(10080, total + rng.choice([0, 0, 0, 1, -1, -60, 30])))


def _percents(rng):
    kind = rng.random()
    if kind < 0.7:
        values = rng.sample([15, 25, 35, 45, 50, 75, 99, 100, 125, 133, 150, 175, 200], 3)
    elif kind < 0.85:
        values = rng.sample([0, rng.randint(1, 60), rng.randint(61, 200)], 3)
    else:
        values = [rng.randint(0, 200) for _ in range(3)]
    return dict(zip(("night_percent", "overtime_percent", "holiday_percent"), values))


def _write(minute):
    day, clock = divmod(minute, DAY)
    return f"{date.fromordinal(day).isoformat()}T{clock // 60:02}:{clock % 60:02}Z"
