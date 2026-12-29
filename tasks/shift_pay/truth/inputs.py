"""Truth inputs: mostly small and close to the boundaries. No grader sees them."""
from datetime import datetime, timedelta
from decimal import Decimal
from itertools import groupby
from math import floor, gcd

FIRST, LAST = datetime(2000, 1, 1), datetime(2099, 12, 31, 23, 59)  # what an input may hold
OFFSETS = [0, 0, 60, 330, 345, 600, 840, -30, -60, -210, -300, -480, -720]
RATES = [1, 25, 50, 75, 1250, 1375, 1501, 2000, 2345, 20000]
NAMES = ["a", "b", "z", "10", "9", "a1", "ab", "b2", "007", "mia", "zoe", "ada"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    return rng.choice([_week_edge, _week_edge, _overtime, _overtime, _breaks, _nights, _holidays, _cents, _mixed, _mixed,
                       _large])(rng)


def _sunday(rng):
    """A Sunday at 00:00 site time, sometimes next to a leap day, a change of year or the end of the calendar."""
    day = datetime(2001, 1, 7) + timedelta(weeks=rng.randint(0, 5100))
    if rng.random() < 0.25:
        day = rng.choice([datetime(2024, 2, 25), datetime(2000, 2, 27), datetime(2024, 12, 29), datetime(2023, 12, 31),
                          datetime(2000, 1, 2), datetime(2099, 12, 27)])
    return day


def _rules(rng, **fixed):
    percents = [0, 10, 25, 25, 50, 50, 100, 150, 200, rng.randint(0, 200)]
    return {
        "break_after": rng.choice([60, 240, 300, 360, 360, 480]),
        "break_minutes": rng.choice([0, 1, 15, 30, 30, 45, 60]),
        "weekly_limit": rng.choice([0, 60, 300, 600, 1000, 2400]),
        "night_percent": rng.choice(percents),
        "overtime_percent": rng.choice(percents),
        "holiday_percent": rng.choice(percents),
        **fixed,
    }


def _build(rng, plans, rules, holidays=()):
    """The input in which each plan, a list of (site start, minutes), is the work of one employee."""
    offset = rng.choice(OFFSETS)
    names = rng.sample(NAMES, len(plans) + rng.choice([0, 0, 1]))
    shifts = []
    for name, plan in zip(names, plans):
        free = datetime.min
        for start, minutes in sorted(plan):
            start = max(start, free)
            free = start + timedelta(minutes=minutes)
            utc = [at - timedelta(minutes=offset) for at in (start, free)]
            if FIRST <= utc[0] and utc[1] <= LAST:
                begin, end = (at.strftime("%Y-%m-%dT%H:%MZ") for at in utc)
                shifts.append({"employee": name, "start": begin, "end": end})
    rng.shuffle(shifts)
    days = [day.date().isoformat() for day in {day for day in holidays if FIRST <= day <= LAST}]
    days.sort()
    rng.shuffle(days)
    return {
        "site": {"utc_offset": f"{'-' if offset < 0 else '+'}{abs(offset) // 60:02}:{abs(offset) % 60:02}",
                 "holidays": days},
        "rules": rules,
        "employees": [{"id": name, "rate": rng.choice([*RATES, rng.randint(1, 20000)])} for name in names],
        "shifts": shifts[:100],
    }


def _near(rng, minutes):
    return max(1, min(1440, minutes + rng.choice([-1, 0, 0, 1, 1, rng.randint(-90, 90)])))


def _week_edge(rng):
    """Shifts across the midnight that begins a week, some with only their break behind it."""
    sunday, rules = _sunday(rng), _rules(rng)
    plans = []
    for _ in range(rng.randint(1, 3)):
        behind = rng.choice([0, 1, rules["break_minutes"], rules["break_minutes"] + 1, rng.randint(1, 500)])
        length = max(behind + rng.randint(0, 300), rng.choice([1, rules["break_after"], rules["break_after"] + 1]))
        plan = [(sunday + timedelta(minutes=behind - length), length)]
        for _ in range(rng.randint(0, 3)):
            plan.append((sunday + timedelta(minutes=rng.randint(-3000, 3000)), rng.randint(1, 600)))
        plans.append(plan)
    return _build(rng, plans, rules, _some_days(rng, sunday, 0.3))


def _some_days(rng, sunday, chance):
    return [sunday + timedelta(days=rng.randint(-2, 7)) for _ in range(3) if rng.random() < chance]


def _overtime(rng):
    """The limit is reached inside a shift, exactly at the end of one, or just not; often at night."""
    sunday = _sunday(rng)
    rules = _rules(rng, weekly_limit=rng.randint(0, 1500))
    plan, at, left = [], sunday + timedelta(minutes=rng.randint(0, 2000)), rules["weekly_limit"]
    for _ in range(rng.randint(2, 6)):
        length = rng.choice([rng.randint(60, 700), _near(rng, max(1, left))])
        plan.append((at, length))
        left -= length - (rules["break_minutes"] if length > rules["break_after"] else 0)
        at += timedelta(minutes=length + rng.choice([0, 1, 480, rng.randint(0, 1500)]))
    return _build(rng, [plan], rules, _some_days(rng, sunday, 0.25))


def _breaks(rng):
    """Shifts of the length that decides about a break, and a minute more or less."""
    sunday = _sunday(rng)
    rules = _rules(rng, break_after=rng.choice([60, 61, 240, 360, 1439, 1440]), break_minutes=rng.randint(1, 60))
    plan, at = [], sunday + timedelta(minutes=rng.randint(0, 3000))
    for _ in range(rng.randint(1, 4)):
        plan.append((at, _near(rng, rules["break_after"])))
        at += timedelta(minutes=1440 + rng.randint(0, 900))
    return _build(rng, [plan], rules, _some_days(rng, sunday, 0.1))


def _nights(rng):
    """Shifts that begin or end at 22:00 or 06:00, give or take a minute."""
    sunday = _sunday(rng)
    rules = _rules(rng, night_percent=rng.choice([10, 25, 50, 200]))
    plan = []
    for day in rng.sample(range(7), rng.randint(1, 4)):
        edge = sunday + timedelta(days=day, hours=rng.choice([6, 22]), minutes=rng.choice([-1, 0, 0, 1]))
        length = rng.choice([1, 2, 60, 480, rng.randint(1, 600)])
        plan.append((edge - timedelta(minutes=rng.choice([0, length])), length))
    return _build(rng, [plan], rules, _some_days(rng, sunday, 0.1))


def _holidays(rng):
    """Shifts into, out of and on holidays, in a week that has or nearly has overtime."""
    sunday = _sunday(rng)
    rules = _rules(rng, weekly_limit=rng.randint(0, 1200))
    days = [sunday + timedelta(days=day) for day in rng.sample(range(-1, 8), rng.randint(1, 3))]
    plan = []
    for day in days:
        plan.append((day + timedelta(minutes=rng.choice([-300, -1, 0, 600, 1200, 1439])), rng.randint(2, 700)))
        if rng.random() < 0.7:
            plan.append((day + timedelta(minutes=rng.randint(-1440, 2880)), rng.randint(60, 700)))
    return _build(rng, [plan], rules, days)


def _cents(rng):
    """Short work at small rates, so that many weeks end on half a cent."""
    sunday = _sunday(rng)
    rules = _rules(rng, break_minutes=rng.choice([0, 30]), night_percent=rng.choice([0, 50, 100]),
                   overtime_percent=rng.choice([0, 50, 100]), holiday_percent=100)
    plans = []
    for _ in range(rng.randint(1, 3)):
        days = rng.sample(range(-7, 7), rng.randint(1, 4))
        plans.append([(sunday + timedelta(days=day, hours=rng.randint(0, 20)), rng.choice([10, 20, 30, 30, 90, 150]))
                      for day in days])
    data = _build(rng, plans, rules, _some_days(rng, sunday, 0.1))
    for employee in data["employees"]:
        employee["rate"] = rng.choice([1, 3, 5, 7, 9, 11, 13, 25, 1501, 1503, 2 * rng.randint(0, 9999) + 1])
    return data


def _mixed(rng):
    """A few employees over two or three weeks, with everything at once."""
    sunday = _sunday(rng)
    rules = _rules(rng, weekly_limit=rng.randint(300, 2400))
    plans = []
    for _ in range(rng.randint(0, 4)):
        plan, at = [], sunday + timedelta(minutes=rng.randint(-5000, 2000))
        for _ in range(rng.randint(1, 8)):
            length = rng.randint(120, 780)
            plan.append((at, length))
            at += timedelta(minutes=length + rng.randint(0, 1600))
        plans.append(plan)
    return _build(rng, plans, rules, _some_days(rng, sunday, 0.4))


def _large(rng):
    """Long shifts at high rates, sometimes with no pause between them."""
    sunday = _sunday(rng)
    rules = _rules(rng, weekly_limit=rng.choice([2400, 6000, 10079, 10080]), break_after=rng.choice([480, 1439, 1440]))
    plan, at = [], sunday - timedelta(minutes=rng.randint(0, 3000))
    for _ in range(rng.randint(8, 18)):
        length = rng.choice([1440, 1440, rng.randint(1200, 1440)])
        plan.append((at, length))
        at += timedelta(minutes=length + rng.choice([0, 0, 0, 1, 300]))
    data = _build(rng, [plan], rules, _some_days(rng, sunday, 0.3))
    data["employees"][0]["rate"] = rng.randint(19000, 20000)
    return data


# For the gap of docs/truth-gaps.md, after the inputs of `generate`.
# The pay of a week in cents, added up from its pieces [(minutes, percent), ...] in ways that are not exact.
INEXACT = [
    lambda pieces, rate: sum(minutes * rate * (100 + percent) / 6000 for minutes, percent in pieces),
    lambda pieces, rate: sum(minutes * (rate / 60) * (1 + percent / 100) for minutes, percent in pieces),
    lambda pieces, rate: sum(minutes * rate / 60 for minutes, _ in pieces) + sum(minutes * rate / 60 * percent / 100 for minutes, percent in pieces),
    lambda pieces, rate: sum(Decimal(minutes * rate * (100 + percent)) / 6000 for minutes, percent in pieces),
    lambda pieces, rate: sum(Decimal(rate) / 60 * minutes * (100 + percent) / 100 for minutes, percent in pieces),
]


def _half_from_pieces(rng):
    """A week that ends on exactly half a cent, though at least two of its pieces (a stretch of one shift with one percentage) are neither whole nor
    half cents. In half of the inputs one of the INEXACT ways ends below the half; the others are any such weeks."""
    wrong = rng.choices(INEXACT, [2, 1, 1, 2, 1])[0] if rng.random() < 0.5 else None  # those with weight 2 are rarely wrong by chance
    while True:
        data = rng.choice([_few_short_shifts, _few_short_shifts, _busy_weeks])(rng)
        weeks = _pieces(data)
        if not weeks:
            continue
        (name, _), pieces = rng.choice(sorted(weeks.items()))
        weight = sum(minutes * (100 + percent) for minutes, percent in pieces)
        step = 6000 // gcd(weight, 6000)
        if step % 2:
            continue  # no rate brings this week to half a cent
        # The rates that do are the odd multiples of step / 2.
        rates = range(step // 2, 20001, step)
        for rate in rng.sample(rates, min(len(rates), 300)):
            if sum(rate * minutes * (100 + percent) % 3000 != 0 for minutes, percent in pieces) < 2:
                continue
            if wrong is None or _half_up(wrong(pieces, rate)) != (weight * rate + 3000) // 6000:
                next(employee for employee in data["employees"] if employee["id"] == name)["rate"] = rate
                return data


def _half_up(value):
    return floor(value + (Decimal("0.5") if isinstance(value, Decimal) else 0.5))


def _few_short_shifts(rng):
    """One employee, two to four shifts by day, all with the same percentage or with overtime from some point on: easy to read."""
    sunday = _sunday(rng)
    rules = _rules(rng, break_after=rng.choice([480, 1440]), weekly_limit=rng.choice([0, 60, 10080, 10080]))
    plan = [(sunday + timedelta(days=day, hours=rng.randint(6, 14)), rng.choice([10 * rng.randint(1, 30), rng.randint(1, 300)]))
            for day in rng.sample(range(7), rng.randint(2, 4))]
    return _build(rng, [plan], rules)


def _busy_weeks(rng):
    """Up to three employees over one or two weeks, with breaks, nights, overtime and holidays."""
    sunday = _sunday(rng)
    plans = []
    for _ in range(rng.randint(1, 3)):
        plan, at = [], sunday + timedelta(minutes=rng.randint(-1500, 1500))
        for _ in range(rng.randint(2, 8)):
            length = rng.choice([30 * rng.randint(1, 24), rng.randint(1, 720)])
            plan.append((at, length))
            at += timedelta(minutes=length + rng.randint(0, 1200))
        plans.append(plan)
    return _build(rng, plans, _rules(rng), _some_days(rng, sunday, 0.3))


def _pieces(data):
    """{(employee, week): [(minutes, percent), ...]}, a piece being a stretch of one shift with one percentage. Goes minute by minute."""
    rules, zone = data["rules"], data["site"]["utc_offset"]
    sunday = datetime(1999, 12, 26) - timedelta(minutes=int(zone[0] + "1") * (int(zone[1:3]) * 60 + int(zone[4:])))  # as a UTC time
    holidays = {(datetime.fromisoformat(day) - datetime(1999, 12, 26)).days for day in data["site"]["holidays"]}
    used, weeks = {}, {}
    for shift in sorted(data["shifts"], key=lambda shift: shift["start"]):
        start, end = (int((datetime.fromisoformat(shift[side][:-1]) - sunday).total_seconds()) // 60 for side in ("start", "end"))
        end -= rules["break_minutes"] if end - start > rules["break_after"] else 0
        minutes = []
        for at in range(start, end):
            week = shift["employee"], at // 10080
            percent = 0 if 360 <= at % 1440 < 1320 else rules["night_percent"]
            if at // 1440 in holidays:
                percent = max(percent, rules["holiday_percent"])
            else:
                used[week] = used.get(week, 0) + 1
                if used[week] > rules["weekly_limit"]:
                    percent = max(percent, rules["overtime_percent"])
            minutes.append((week, percent))
        for (week, percent), group in groupby(minutes):
            weeks.setdefault(week, []).append((len(list(group)), percent))
    return weeks


GAPS = [("half_from_pieces", 150, _half_from_pieces)]
