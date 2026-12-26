"""Allowed inputs around month ends, closed days, exact halves of a cent and extra payments near a payment date."""
from calendar import monthrange
from datetime import date, timedelta
from math import gcd

DAY = timedelta(days=1)
RATES = [50, 75, 100, 125, 150, 200, 240, 250, 300, 375, 400, 480, 500, 600, 625, 750, 800, 1000, 1200, 1250, 1500, 2000,
         2400, 2500, 3000]


def _month_later(day, months, wanted):
    years, month = divmod(day.month - 1 + months, 12)
    year, month = day.year + years, month + 1
    return date(year, month, min(wanted, monthrange(year, month)[1]))


def _closed(day, holidays):
    return day.weekday() >= 5 or day in holidays


def _taken(due, holidays):
    for step in DAY, -DAY:
        day = due
        while _closed(day, holidays):
            day += step
        if day.month == due.month:
            return day


def _first_dates(rng):
    wanted = rng.choice([31, 31, 31, 31, 30, 30, 30, 29, 29, 28, 1, 2] + [rng.randint(3, 27)] * 5)
    while True:
        year = rng.randint(2019, 2032) if rng.random() < 0.9 else rng.randint(2001, 2070)
        month = rng.choice([1, 1, 2, 3, 12, *range(1, 13)])
        if wanted <= monthrange(year, month)[1]:
            break
    first = date(year, month, wanted)
    back = _month_later(first, -rng.choice([1, 1, 1, 2, 3, 6]), 31)
    start = rng.choice([
        back,
        back,
        back.replace(day=min(30, back.day)),
        back.replace(day=min(wanted, back.day)),
        back.replace(day=rng.randint(1, back.day)),
        first - DAY,
        first - timedelta(days=rng.randint(2, 75)),
    ])
    return start, first


def _money(rng, every, count):
    """principal, rate, and the unit that extra payments come in."""
    if rng.random() < 0.2:
        return rng.randint(10**4, 10**rng.choice([5, 7, 9])), rng.choice([0, 1, 3000] + [rng.randint(1, 3000)] * 9), 1
    while True:
        rate = rng.choice(RATES)
        a_period = 30 * rate * every
        unit = 1800000 // gcd(1800000, a_period)
        if a_period * unit // 1800000 % 2:
            break
    # An odd number of units gives an exact half of a cent for a period of `every` months of 30 days.
    size = rng.choice([10**5, 10**6, 10**7])
    if rng.random() < 0.35:
        return unit * (2 * rng.randint(10**4 // unit + 1, size // unit + 10**4 // unit + 2) + 1), rate, unit
    most = max(1, size // (unit * count))
    regular = unit * (2 * rng.randint(0, most) + 1)
    while regular * count < 10**4:
        regular += 2 * unit * rng.randint(1, 10**4 // unit + 1)
    return regular * count, rate, unit


def _holidays(rng, dues):
    holidays = set()
    special = [due for due in dues if due.weekday() >= 5 or (due + 4 * DAY).month != due.month]
    for _ in range(rng.choice([0, 1, 2, 3, 3, 4])):
        due = rng.choice(special if special and rng.random() < 0.7 else dues)
        for _ in range(rng.choice([1, 1, 2, 2, 3])):
            holidays.add(_taken(due, holidays))
    if rng.random() < 0.3:
        due = rng.choice(dues)
        holidays.add(due + rng.randint(-4, 4) * DAY)
    holidays = [day for day in sorted(holidays) if 2000 <= day.year <= 2099]
    rng.shuffle(holidays)
    return holidays[:10]


def _near(rng, due, taken):
    if rng.random() < 0.4:
        return taken
    return rng.choice([due, taken - DAY, taken + DAY, due - DAY, due + DAY, taken - rng.randint(2, 25) * DAY])


def _extras(rng, principal, regular, unit, dues, taken, start):
    kind = rng.choice(["none", "none", "none", "some", "some", "some", "some", "ends", "ends", "ends"])
    if kind == "none":
        return []
    extras, spent = [], 0
    n_end = rng.randrange(len(dues))
    for _ in range(rng.randint(1, 5) if kind == "some" else rng.choice([0, 0, 1, 2])):
        n = rng.randrange(len(dues) if kind == "some" else n_end + 1)
        amount = unit * rng.randint(1, max(1, principal // (12 * unit)))
        day = _near(rng, dues[n], taken[n])
        extras.append((day, amount))
        spent += amount
        if rng.random() < 0.3:
            extras.append((day, unit * rng.randint(1, 9)))
            spent += extras[-1][1]
    if kind == "ends":
        owed = principal - n_end * regular - spent
        amount = owed + rng.choice([0, 0, -1, 1, -regular, -regular, -regular - 1, 1 - regular, -regular // 2,
                                    rng.randint(1, principal)])
        day = rng.choice([taken[n_end], taken[n_end], taken[n_end] - DAY, dues[n_end]])
        extras.append((day, amount))
        for _ in range(rng.choice([0, 1, 2])):
            extras.append((day + rng.choice([0, 0, 1, 40]) * DAY, rng.randint(1, principal)))
    if rng.random() < 0.3:
        extras.append((max(taken[-1], dues[-1]) + rng.choice([0, 1, 30]) * DAY, unit * rng.randint(1, 50)))
    if rng.random() < 0.15:
        extras.append((start + DAY, unit))
    rng.shuffle(extras)
    return [{"date": day.isoformat(), "amount": min(amount, 10**9)} for day, amount in extras
            if start < day and day.year <= 2099 and amount >= 1][:20]


def generate(rng):
    """One input. `rng` is a random.Random."""
    start, first = _first_dates(rng)
    every = rng.choice([1, 1, 1, 1, 2, 3, 3, 4, 6, 12, rng.randint(1, 12)])
    count = rng.choice([1, 2, 3, 60 if every < 4 else 7] + [rng.randint(4, 14)] * 14)
    dues = [_month_later(first, n * every, first.day) for n in range(count)]
    principal, rate, unit = _money(rng, every, count)
    holidays = _holidays(rng, dues)
    taken = [_taken(due, holidays) for due in dues]
    return {
        "principal": principal,
        "rate": rate,
        "start": start.isoformat(),
        "first_due": first.isoformat(),
        "every": every,
        "count": count,
        "holidays": [day.isoformat() for day in holidays],
        "extras": _extras(rng, principal, principal // count, unit, dues, taken, start),
    }
