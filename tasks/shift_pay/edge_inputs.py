"""The edge grader's inputs: the edges spec.md names, written from the spec alone before any wrong solution existed.

Edges, all in site time:
- a shift as long as break_after, and one a minute longer
- two shifts without a pause that are longer than break_after only together
- a break of 0 minutes
- a break that begins at or runs past midnight, 22:00 or 06:00
- a shift whose only minutes in its last week are its break
- a shift over midnight, and one from Saturday to Sunday
- a shift that starts at midnight, and one that ends at midnight
- paid work that starts or ends at 22:00 or 06:00, or one minute from it
- a UTC date that differs from the site's, for offsets above 0 and below 0
- a negative offset with minutes
- a week's counted minutes equal to weekly_limit, and one above it
- the limit reached inside a shift
- a limit of 0
- a week with holiday work and overtime
- a shift that runs into a holiday or out of one
- night work on a holiday, and overtime at night
- overtime minutes when another percentage that applies is higher
- overtime or night percentages of 0
- pay on exactly half a cent
- a shift of 1 minute, and one of 24 hours
- ids where one begins another, and ids that begin with a digit
- an employee without shifts
- no shifts
- a week over a new year
"""
from datetime import datetime, timedelta

MINUTE, DAY = timedelta(minutes=1), timedelta(days=1)
OFFSETS = [0, 60, -300, 840, -720, 330, 345, -210, -570, 600]
IDS = ["a", "a1", "a10", "a2", "b", "10", "9", "1a"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    offset = rng.choice(OFFSETS)
    sunday = rng.choice([datetime(rng.randint(2001, 2097), 12, 31), datetime(2024, 3, 3), datetime(2024, 6, 9)])
    sunday -= DAY * ((sunday.weekday() + 1) % 7)
    rules = {
        "break_after": rng.choice([60, 240, 360, 360, 480, 1440]),
        "break_minutes": rng.choice([0, 1, 30, 30, 45, 60]),
        "weekly_limit": rng.choice([0, 10080, 600, 2400]),
        "night_percent": rng.choice([0, 25, 25, 50, 100]),
        "overtime_percent": rng.choice([0, 25, 50, 50, 100]),
        "holiday_percent": rng.choice([0, 50, 100, 100, 200]),
    }
    employees = [{"id": name, "rate": rng.choice([1, 1000, 1501, 1999, 2150, 20000])} for name in rng.sample(IDS, rng.randint(1, 4))]
    shifts = []
    if rng.random() > 0.04:
        for employee in employees:
            if rng.random() < 0.8:
                shifts += _shifts(rng, employee["id"], sunday, rules)
    holidays = set()
    if shifts and rng.random() < 0.6:
        for _ in range(rng.randint(1, 2)):
            _, start, end = rng.choice(shifts)
            holidays.add(rng.choice([start, end, end, end + DAY]).date())
    if shifts and rng.random() < 0.7:
        _set_limit(rng, shifts, holidays, rules)
    if rng.random() < 0.5:
        _add_half_cent(rng, employees, shifts, sunday + DAY * 16, rules)

    rng.shuffle(shifts)
    write = lambda at: (at - MINUTE * offset).strftime("%Y-%m-%dT%H:%MZ")
    sign = "-" if offset < 0 else rng.choice("+-") if offset == 0 else "+"
    return {
        "site": {
            "utc_offset": f"{sign}{abs(offset) // 60:02}:{abs(offset) % 60:02}",
            "holidays": sorted(day.isoformat() for day in holidays),
        },
        "rules": rules,
        "employees": employees,
        "shifts": [{"employee": name, "start": write(start), "end": write(end)} for name, start, end in shifts],
    }


def _shifts(rng, name, sunday, rules):
    """Shifts of one employee as (id, start, end) in site time, each with one of its ends near a bound of the day."""
    shifts, free = [], sunday - DAY
    longest, pause = rules["break_after"], rules["break_minutes"]
    for day in sorted(rng.sample(range(0, 9), rng.randint(1, 6))) + [7] * (rng.random() < 0.3):
        length = rng.choice([longest, longest + 1, longest + 1, longest - 1, longest + pause, 480, 600, 1, 1440])
        length = MINUTE * min(length, 1440)
        bound = sunday + DAY * day + timedelta(hours=rng.choice([0, 0, 6, 22])) + MINUTE * rng.choice([0, 0, 0, 1, -1])
        start = rng.choice([bound, bound - length, bound - length + MINUTE * pause, bound - length // 2])
        if shifts and rng.random() < 0.25:
            start = free
        if start >= free:
            free = start + length
            shifts.append((name, start, free))
    return shifts


def _set_limit(rng, shifts, holidays, rules):
    """Put the weekly limit on what one employee has worked in a week, up to the end of some shift."""
    name, start, _ = rng.choice(shifts)
    sunday = (start - DAY * ((start.weekday() + 1) % 7)).replace(hour=0, minute=0)
    worked, ends = 0, []
    for _, start, end in sorted(shift for shift in shifts if shift[0] == name):
        if end - start > MINUTE * rules["break_after"]:
            end -= MINUTE * rules["break_minutes"]
        while start < end:
            worked += sunday <= start < sunday + DAY * 7 and start.date() not in holidays
            start += MINUTE
        ends.append(worked)
    limit = rng.choice([ends[-1], ends[-1], rng.choice(ends)]) - rng.choice([0, 0, 1, 1, 90])
    rules["weekly_limit"] = min(max(limit, 0), 10080)


def _add_half_cent(rng, employees, shifts, tuesday, rules):
    """One more employee, whose only shift is short and ends on half a cent, if a rate does that."""
    minutes, night = rng.randint(1, 59), rng.random() < 0.4
    if 0 < rules["weekly_limit"] < minutes:
        return
    percents = [0] + [rules["night_percent"]] * night + [rules["overtime_percent"]] * (rules["weekly_limit"] == 0)
    earned = minutes * (100 + max(percents))
    rates = [rate for rate in range(1, 6001) if rate * earned % 6000 == 3000]
    if rates:
        start = tuesday + timedelta(hours=23 if night else 10)
        employees.append({"id": "h", "rate": rng.choice(rates)})
        shifts.append(("h", start, start + MINUTE * minutes))
