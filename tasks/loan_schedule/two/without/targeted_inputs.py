"""Targeted inputs: month ends, moved payment dates, halves of a cent, and extra payments on and around payment dates."""
from calendar import monthrange
from datetime import date, timedelta
from math import gcd

DAY = timedelta(days=1)
HALF, WHOLE = 1800000, 3600000


def _month(day, months, wanted=None):
    index = day.year * 12 + day.month - 1 + months
    year, month = index // 12, index % 12 + 1
    return date(year, month, min(wanted or day.day, monthrange(year, month)[1]))


def _is_open(day, holidays):
    return day.weekday() < 5 and day not in holidays


def _taken(due, holidays):
    days = [due.replace(day=n) for n in range(1, monthrange(due.year, due.month)[1] + 1)]
    working = [day for day in days if _is_open(day, holidays)]
    return min((day for day in working if day >= due), default=working[-1])


def _with_halves(rng, low, high, factor):
    """An amount from low to about high for which amount * factor / WHOLE ends in exactly half a cent, if there is one."""
    amount = rng.randint(low, high)
    shared = gcd(factor, WHOLE)
    if not factor or HALF % shared:
        return amount
    step = WHOLE // shared
    first = HALF // shared * pow(factor // shared, -1, step) % step if step > 1 else 0
    return first + step * -(-max(0, amount - first) // step)


def _dates(rng):
    """start and first_due"""
    kind = rng.random()
    year = rng.choice([2023, 2024, 2025, 2027, 2028, rng.randint(2003, 2045)])
    if kind < 0.12:  # from the 30th to the 31st of one month
        month = rng.choice([1, 3, 5, 7, 8, 10, 12])
        return date(year, month, 30), date(year, month, 31)
    day = rng.choice([31, 31, 31, 30, 30, 29, 28, 28, rng.randint(1, 28), rng.randint(1, 28)])
    month = rng.choice([1, 2, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12])
    first = date(year, month, min(day, monthrange(year, month)[1]))
    before = _month(first, -rng.choice([1, 1, 1, 2, 3, 6, 12, 14]))
    length = monthrange(before.year, before.month)[1]
    return before.replace(day=rng.choice([length, length, length - 1, min(30, length), 29 if length > 28 else 28,
                                          rng.randint(1, 27)])), first


def _days(one, two):
    first = 30 if (one + DAY).month != one.month else one.day
    second = 30 if two.day == 31 and first == 30 else two.day
    return 360 * (two.year - one.year) + 30 * (two.month - one.month) + second - first


def generate(rng):
    """One input. `rng` is a random.Random."""
    start, first = _dates(rng)
    every = rng.choice([1, 1, 1, 1, 2, 3, 3, 6, 12, rng.randint(1, 12)])
    count = rng.choice([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 24])
    if rng.random() < 0.03:
        count = 60
    if count > 24:
        every = min(every, 3)
    dues = [_month(first, n * every, first.day) for n in range(count)]

    holidays = set()
    for due in rng.sample(dues[:10], min(len(dues[:10]), rng.randint(0, 4))):
        style = rng.random()
        if style < 0.45:
            holidays.add(_taken(due, holidays))
        elif style < 0.8:  # two working days in a row
            holidays.add(_taken(due, holidays))
            holidays.add(_taken(due, holidays))
        else:
            holidays.add(due + timedelta(days=rng.randint(-3, 3)))
    if rng.random() < 0.3:
        holidays.add(first + timedelta(days=5 - first.weekday()))
    paid = [_taken(due, holidays) for due in dues]

    rate = rng.choice([600, 1200, 300, 450, 725, 2400, 3000, rng.randint(1, 3000), rng.randint(1, 3000)])
    if rng.random() < 0.03:
        rate = 0
    style = rng.random()
    if style < 0.3:  # halves in many payments
        principal = count * _with_halves(rng, 10000, 200000, rate * 30 * every)
    elif style < 0.6:  # a half in the first payment
        principal = _with_halves(rng, 10000, 3000000, rate * (_days(start, first) or 30))
    elif style < 0.9:
        principal = rng.randint(10000, 5000000)
    else:
        principal = rng.randint(10**8, 10**9)
    principal = min(principal, 10**9)

    extras = []
    amount_of = principal // count
    style = rng.random()
    if style < 0.7:
        # In the later payments only, or anywhere.
        begin = rng.randint(count // 3, count - 1) if style < 0.3 else 0
        for n in rng.sample(range(begin, count), min(count - begin, rng.randint(1, 4))):
            low, high = sorted((dues[n], paid[n]))
            day = rng.choice([paid[n], paid[n], paid[n] - DAY, paid[n] + DAY, dues[n],
                              low + timedelta(days=rng.randint(0, (high - low).days)),
                              paid[n] - timedelta(days=rng.randint(2, 25))])
            for _ in range(rng.choice([1, 1, 2])):
                extras.append((day, rng.choice([amount_of, amount_of // 2 + 1, amount_of + 1, rng.randint(1, amount_of),
                                                rng.randint(1, principal // 3)])))
        if rng.random() < 0.2:  # enough for the rest of the loan
            n = rng.randrange(begin, count)
            extras.append((rng.choice([paid[n], paid[n] - DAY]),
                           rng.choice([principal, max(1, principal - (n + 1) * amount_of),
                                       max(1, principal - n * amount_of)])))
        if rng.random() < 0.2:
            extras.append((paid[-1] + timedelta(days=rng.randint(0, 3)), rng.randint(1, principal)))
    extras = [{"date": day.isoformat(), "amount": amount} for day, amount in extras if day > start]
    rng.shuffle(extras)
    closed = [day.isoformat() for day in sorted(holidays)]
    rng.shuffle(closed)
    return {"principal": principal, "rate": rate, "start": start.isoformat(), "first_due": first.isoformat(),
            "every": every, "count": count, "holidays": closed, "extras": extras}
