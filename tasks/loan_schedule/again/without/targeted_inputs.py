"""Inputs for loan_schedule, aimed at the rules of spec.md. Every choice goes through `rng`."""
from calendar import monthrange
from datetime import date, timedelta

TOP = 10**9
END = date(2099, 12, 31)


def generate(rng):
    every = rng.choice([1, 1, 1, 1, 1, 2, 2, 3, 3, 4, 5, 6, 8, 12])
    count = rng.choice([1, 2, 3, 4, 5, 6, 6, 7, 8, 9, 10, 11, 12, 13, 14, 18, 24, 60])
    first = _first_due(rng, 2100 * 12 - (count - 1) * every)
    start = _start(rng, first)
    dues = [_due(first, n * every) for n in range(count)]
    holidays = _holidays(rng, dues)
    paid = [_near_open(day, holidays) for day in dues]

    unit, principal, rate = _money(rng, every, count)
    extras = _extras(rng, start, dues, paid, unit, principal, count)
    holidays = [day.isoformat() for day in holidays]
    rng.shuffle(holidays)
    rng.shuffle(extras)
    return {"principal": principal, "rate": rate, "start": start.isoformat(), "first_due": first.isoformat(),
            "every": every, "count": count, "holidays": holidays, "extras": extras}


def _first_due(rng, limit):
    """`limit` is the first month, counted from year 0, in which it may not fall."""
    index = rng.randint(2001 * 12, min(limit, 2060 * 12) - 1)
    if rng.random() < 0.6:
        index = min(index // 12 * 12 + rng.choice([0, 0, 1, 1, 2, 7, 11]), limit - 1)
    year, month = index // 12, index % 12 + 1
    length = monthrange(year, month)[1]
    day = rng.choice([31, 31, 31, 30, 30, 30, 29, 29, 28, 28, 27, 1, 2, rng.randint(1, 28), rng.randint(1, 28)])
    return date(year, month, min(day, length))


def _start(rng, first):
    kind = rng.random()
    if kind < 0.1 and first.day > 1:
        return first - timedelta(days=rng.randint(1, first.day - 1))
    back = rng.choice([1, 1, 1, 2, 3, 6, 13]) if kind < 0.95 else rng.randint(20, 300)
    index = max(first.year * 12 + first.month - 1 - back, 2000 * 12)
    if rng.random() < 0.35:
        while index % 12 != 1 and index > 2000 * 12 + 1:
            index -= 1
    year, month = index // 12, index % 12 + 1
    length = monthrange(year, month)[1]
    day = rng.choice([length, length, length, 30, 29, 28, first.day, rng.randint(1, 28), rng.randint(1, 28)])
    return date(year, month, min(day, length))


def _due(first, months):
    index = first.year * 12 + first.month - 1 + months
    year, month = index // 12, index % 12 + 1
    return date(year, month, min(first.day, monthrange(year, month)[1]))


def _near_open(day, holidays):
    """The open day closest to `day` in its month, later ones first."""
    month = [date(day.year, day.month, d + 1) for d in range(monthrange(day.year, day.month)[1])]
    is_open = [d for d in month if d.weekday() < 5 and d not in holidays]
    return min(is_open, key=lambda d: (d < day, abs((d - day).days)))


def _holidays(rng, dues):
    found = set()
    for _ in range(rng.choice([0, 1, 2, 3, 4, 5, 6])):
        due = rng.choice(dues[:12])
        kind = rng.random()
        if kind < 0.6:
            found.add(_near_open(due, found))
        elif kind < 0.75:
            found.add(due)
        else:
            found.add(due + timedelta(days=rng.randint(-3, 4)))
    return sorted(day for day in found if day <= END)[:10]


def _money(rng, every, count):
    """(unit of all amounts, principal, rate)"""
    if rng.random() < 0.5:
        # Half a cent of interest on each unit for a regular period.
        product = 60000 // every
        rate = rng.choice([r for r in (100, 200, 250, 300, 400, 500, 600, 750, 1000, 1200, 1500, 2000, 2500, 3000)
                           if product % r == 0])
        unit = product // rate
        size = rng.choice([1, 3, 5, 7, 9, 11, 21, 101, 333])
        while unit * count * size < 10000:
            size = size * 3 + 2 * rng.randint(0, 3)
        return unit, unit * count * size, rate
    rate = rng.choice([rng.randint(1, 300), rng.randint(300, 3000), rng.randint(300, 3000), 0 if rng.random() < 0.2 else 725])
    principal = rng.choice([rng.randint(10000, 99999), rng.randint(10**6, 10**7), rng.randint(10**7, 10**8), rng.randint(10**8, TOP)])
    if rng.random() < 0.3:
        principal = max(principal // count, -(-10000 // count)) * count
    return 1, min(principal, TOP // count * count), rate


def _extras(rng, start, dues, paid, unit, principal, count):
    regular = principal // count
    extras = []

    def add(day, amount):
        if start < day <= END and len(extras) < 20:
            extras.append({"date": day.isoformat(), "amount": max(1, min(amount, TOP))})

    def small():
        top = max(1, regular // unit)
        return unit * rng.randint(1, max(1, rng.choice([top // 3, top, 2 * top])))

    def place(n):
        kind = rng.random()
        if kind < 0.45:
            return paid[n]
        if kind < 0.6:
            return dues[n]
        if kind < 0.75:
            return paid[n] + timedelta(days=rng.choice([-1, 1]))
        low, high = sorted((dues[n], paid[n]))
        if kind < 0.9:
            return low + timedelta(days=rng.randint(0, (high - low).days))
        return start + timedelta(days=rng.randint(1, max(1, (paid[n] - start).days)))

    for _ in range(rng.choice([0, 1, 2, 3, 3, 4, 5, 6])):
        day = place(rng.randrange(min(count, 14)))
        for _ in range(rng.choice([1, 1, 1, 2])):
            add(day, small())
    end = rng.random()
    if end < 0.4:
        # More than what is still owed, late in the schedule.
        n = rng.randrange(count // 2, count)
        day = rng.choice([paid[n], paid[n], paid[n] - timedelta(days=1), dues[n], paid[n] + timedelta(days=1)])
        big = rng.choice([principal, principal, principal * 2, principal - n * regular])
        add(day, big)
        if rng.random() < 0.5:
            add(rng.choice([day, day + timedelta(days=1), dues[-1] + timedelta(days=5)]), small())
    elif end < 0.55:
        add(rng.choice([paid[-1] + timedelta(days=1), dues[-1], dues[-1] + timedelta(days=9)]), small())
    return extras
