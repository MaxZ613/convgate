"""Targeted inputs for shift_pay: shifts that touch midnights, week ends, night hours, holidays, break and overtime limits."""
from datetime import date, datetime, timedelta

DAY, WEEK = 1440, 10080
ZERO = datetime(2000, 1, 2)  # a Sunday; site minutes are counted from here
IDS = ["a", "a1", "ab", "b", "10", "9", "2", "z", "0a", "aa", "a10", "a2", "b0", "zz9", "1", "kim", "kimo", "k",
       "abcdefghij0123456789", "abcdefghij012345678"]
OFFSETS = [-720, -570, -480, -300, -210, -90, 0, 60, 210, 330, 345, 480, 600, 765, 840]


def generate(rng):
    """One input. `rng` is a random.Random."""
    large = rng.random() < 0.03
    offset = rng.choice(OFFSETS) if rng.random() < 0.8 else rng.randint(-720, 840)
    sunday = _sunday(rng)
    after = rng.choice([60, 240, 300, 360, 480, rng.randint(60, 600)])
    unpaid = rng.choice([15, 30, 45, 60, rng.randint(1, 60), rng.randint(1, 60)]) if rng.random() < 0.95 else 0
    people = rng.randint(8, 20) if large else rng.choice([1, 2, 2, 3, 3, 4])
    employees = [{"id": name, "rate": _rate(rng)} for name in rng.sample(IDS, people)]

    spans = {}
    for n, employee in enumerate(employees):
        if n and rng.random() < 0.12:
            continue
        count = rng.randint(2, 100 // people) if large else rng.randint(2, 7)
        spans[employee["id"]] = _chain(rng, sunday, after, unpaid, count)

    worked = sorted({minute // DAY for chain in spans.values() for start, end in chain for minute in (start, end - 1)})
    holidays = set()
    if rng.random() < 0.85:
        holidays.update(rng.sample(worked, min(len(worked), rng.choice([1, 1, 2, 3]))))
        if rng.random() < 0.3:
            holidays.add(rng.choice([worked[0] - 1, worked[-1] + 1]))
    holidays = [(ZERO + timedelta(days=day)).date().isoformat() for day in holidays]
    if rng.random() < 0.2:
        day = (ZERO + timedelta(days=rng.choice(worked))).date()
        other = day + timedelta(days=364 if day.year < 2050 else -364)
        holidays = list(dict.fromkeys([*holidays, other.isoformat()]))
    rng.shuffle(holidays)

    night, overtime, holiday = _percents(rng)
    shifts = [{"employee": name, "start": _utc(start, offset), "end": _utc(end, offset)}
              for name, chain in spans.items() for start, end in chain]
    rng.shuffle(shifts)
    return {
        "site": {"utc_offset": f"{'-' if offset < 0 else '+'}{abs(offset) // 60:02}:{abs(offset) % 60:02}", "holidays": holidays},
        "rules": {"break_after": after, "break_minutes": unpaid, "weekly_limit": _limit(rng, spans, after, unpaid),
                  "night_percent": night, "overtime_percent": overtime, "holiday_percent": holiday},
        "employees": employees,
        "shifts": shifts,
    }


def _sunday(rng):
    """The site minute at which a week begins, often one near the end of a year or of February."""
    year = rng.randint(2001, 2098)
    if rng.random() < 0.5:
        near = date(year, *rng.choice([(1, 1), (12, 28), (2, 27), (3, 1)]))
    else:
        near = date(year, 1, 1) + timedelta(days=rng.randint(0, 364))
    return (near - ZERO.date()).days // 7 * WEEK


def _rate(rng):
    return rng.choice([rng.choice([3000, 9000, 15000]), 60 * rng.randint(0, 332) + 30, rng.randint(6000, 20000),
                       rng.randint(6000, 20000), rng.randint(1, 6000)])


def _percents(rng):
    kind = rng.random()
    if kind < 0.25:
        percents = [25, 50, 100]
    elif kind < 0.9:
        percents = rng.sample(range(5, 201), 3)
    else:
        percents = [0, rng.randint(1, 200), rng.choice([0, 200])]
    rng.shuffle(percents)
    return percents


def _chain(rng, sunday, after, unpaid, count):
    """Shifts of one employee as (start, end) in site minutes, in order, usually on both sides of a week's end."""
    at = sunday + rng.randint(3 * DAY, 6 * DAY + 720)
    chain = []
    for _ in range(count):
        length = rng.choice([after, after + 1, after + unpaid, after + unpaid + 1, after - 1, rng.randint(1, 60),
                             rng.randint(60, 720), rng.randint(240, 720), rng.randint(after + 1, min(1440, after + 600))])
        if rng.random() < 0.03:
            length = 1440
        length = max(1, min(1440, length))
        start = at
        weekend = False
        if rng.random() < 0.65:
            weekend = rng.random() < 0.3
            clock = 0 if weekend else rng.choice([0, 0, 360, 1320])
            period = WEEK if weekend else DAY
            paid = length - (unpaid if length > after else 0)
            back = rng.choice([0, length, paid, rng.randint(0, length), rng.randint(0, length)]) + rng.choice([0, 0, 0, 1, -1])
            start = at + (clock - back - at) % period
            if start - at > 3 * DAY:
                start, weekend = at, False
        chain.append((start, start + length))
        if weekend and rng.random() < 0.4:
            break
        at = start + length + rng.choice([0, 0, rng.randint(1, 120), rng.randint(300, 960), rng.randint(300, 960),
                                          rng.randint(960, 2 * DAY)])
    return chain


def _limit(rng, spans, after, unpaid):
    """A weekly limit close to what one of the employees works in a week."""
    weeks = {}
    for name, chain in spans.items():
        for start, end in chain:
            end -= unpaid if end - start > after else 0
            for week in range(start // WEEK, (end - 1) // WEEK + 1):
                part = min(end, (week + 1) * WEEK) - max(start, week * WEEK)
                weeks[name, week] = weeks.get((name, week), 0) + part
    total = rng.choice(sorted(weeks.values()))
    kind = rng.random()
    if kind < 0.05:
        return 0
    if kind < 0.2:
        return max(0, min(WEEK, total + rng.choice([0, -1, 1])))
    if kind < 0.93:
        return int(total * rng.uniform(0.2, 0.9))
    return rng.choice([2400, WEEK])


def _utc(minute, offset):
    return (ZERO + timedelta(minutes=minute - offset)).strftime("%Y-%m-%dT%H:%MZ")
