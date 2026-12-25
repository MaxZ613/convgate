"""Loans whose due dates fall on month ends, weekends and holidays, with extra payments around the payment dates."""
from calendar import monthrange
from datetime import date, timedelta
from math import gcd

DAY = timedelta(days=1)
YEAR = 3600000  # 10000 basis points times 360 days
RATES = [300, 600, 900, 1200, 1500, 1800, 2400, 3000]


def due_date(first, months):
    years, month = divmod(first.month - 1 + months, 12)
    year, month = first.year + years, month + 1
    return date(year, month, min(first.day, monthrange(year, month)[1]))


def free_days(due):
    """One or two days off that keep the payment from its due date, and from the first other day one would try."""
    return {4: [0, 3], 5: [2], 6: [1]}.get(due.weekday(), [0, 1])


def generate(rng):
    every = rng.choice([1, 1, 1, 1, 1, 1, 2, 2, 3, 3, 4, 5, 6, 12])
    count = rng.choice([1, 2, 3, 5, 60]) if rng.random() < 0.15 else rng.randint(7, 20)
    span = (count - 1) * every
    year = rng.randint(2000, 2099 - (span + 11) // 12)
    month = rng.randint(1, 12)
    wanted = rng.choice([31, 31, 31, 31, 30, 30, 29, 28, 1, 2, rng.randint(1, 31), rng.randint(1, 27), rng.randint(1, 27)])
    while monthrange(year, month)[1] < min(wanted, 31) and wanted > 28:
        month = rng.randint(1, 12)
        wanted = wanted if month != 2 else 28
    first = max(date(year, month, wanted), date(2000, 1, 30))
    back = rng.choice([1, 2, 27, 28, 29, 30, 31, 45, 59, 60, 61, 92, rng.randint(1, 200)])
    start = max(date(2000, 1, 1), first - back * DAY)
    if rng.random() < 0.5:  # the last day of an earlier month
        earlier = start.replace(day=1) - DAY
        start = earlier if earlier.year >= 2000 else start
    if wanted <= 27 and rng.random() < 0.7:  # no month end anywhere
        earlier = (first.replace(day=1) - rng.choice([1, 1, 40, 70]) * DAY).replace(day=rng.randint(1, 27))
        start = earlier if earlier.year >= 2000 else start

    dues = [due_date(first, n * every) for n in range(count)]
    holidays = {due + step * DAY for due in rng.sample(dues, min(count, rng.choice([0, 2, 3, 4, 5])))
                for step in free_days(due)}
    holidays = [day.isoformat() for day in sorted(holidays) if day.year <= 2099][:10]

    early = rng.random() < 0.3  # extra payments only before the month of the first payment
    extras = []

    def add(amount, day=None):
        if day is None:
            open_days = [due for due in dues if due.weekday() < 5 and due.isoformat() not in holidays] or dues
            day = rng.choice(open_days[:-(count // 4)] if count > 7 and len(open_days) > count // 4 else open_days)
            day += rng.choice([0, 0, 0, 0, 1, -1, 2, 3, -2, -3, rng.randint(-30, 30)]) * DAY
        extras.append((day, amount))

    if rng.random() < 0.5:  # whole parts, and many interests that are an exact half of a cent
        # `unit` cents bear an odd number of half cents in `every` months.
        rate = rng.choice([rate for rate in RATES if YEAR // gcd(rate, YEAR) % gcd(4 * every, 128) == 0])
        times = YEAR // gcd(rate, YEAR)
        unit = times // gcd(times, 60 * every)
        regular = unit * (2 * rng.randint(0, 25) + 1)
        while regular * count < 10000:
            regular += 2 * unit * (1 + 2000 // (unit * count))
        principal = regular * count
        if not early and count > 2:
            add(unit * rng.randint(1, max(1, 2 * regular // unit)),
                rng.choice([due for due in dues[:-1] if due.weekday() < 5 and due.isoformat() not in holidays] or dues))
            for _ in range(rng.randint(0, 4)):
                add(unit * rng.randint(1, max(1, 2 * regular // unit)))
    else:  # a remainder is left for the last payment, unless extra payments of more than a few cents are made
        rate = rng.choice([0, 1, 3000, 777, rng.randint(1, 3000), rng.randint(300, 3000), rng.randint(300, 3000)])
        principal = rng.choice([rng.randint(10000, 10**5), rng.randint(10**5, 10**7), rng.randint(10**8, 10**9 - 60)])
        principal += (count - 1 - principal % count) if rng.random() < 0.7 else 0
        if not early:
            for _ in range(rng.choice([0, 0, 1, 2])):
                add(1)
            if rng.random() < 0.15:
                for _ in range(rng.randint(1, 5)):
                    add(rng.randint(1, principal // 6))
    room = (first.replace(day=1) - start).days - 1
    if early and room > 0:
        for _ in range(rng.randint(0, 2)):
            add(rng.choice([1, 20, 1000, principal // 8]), start + rng.randint(1, room) * DAY)
    if not early and rng.random() < (0.45 if principal % count == 0 else 0.15):  # more than is owed, with another on the same day or later
        add(rng.choice([principal, 10**9]), rng.choice(dues[count // 2:]) + rng.choice([0, 0, -1, 1]) * DAY)
        if rng.random() < 0.5:
            add(rng.randint(1, principal), extras[-1][0] + rng.choice([0, 1]) * DAY)
    if rng.random() < 0.15:
        add(100, dues[-1] + 40 * DAY)
    if extras and not early and rng.random() < 0.3:
        add(extras[0][1], extras[0][0])
    extras = [{"date": day.isoformat(), "amount": amount} for day, amount in extras if start < day and day.year <= 2099]
    rng.shuffle(extras)
    rng.shuffle(holidays)
    return {"principal": principal, "rate": rate, "start": start.isoformat(), "first_due": first.isoformat(),
            "every": every, "count": count, "holidays": holidays, "extras": extras}
