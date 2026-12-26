"""Targeted inputs: month ends, short months, closed days in a row, exact halves of a cent, and extra payments around
payment dates."""
from calendar import monthrange
from datetime import date, timedelta

DAY = timedelta(days=1)


def _month(day, months, wanted=None):
    """The date some months after `day`, on day `wanted` of the month or the last one there is."""
    years, month = divmod(day.month - 1 + months, 12)
    year, month = day.year + years, month + 1
    return date(year, month, min(wanted or day.day, monthrange(year, month)[1]))


def _open_day(due, holidays):
    """A likely payment date."""
    for step in DAY, -DAY:
        day = due
        while day.weekday() > 4 or day in holidays:
            day += step
        if day.month == due.month:
            break
    return day


def _dates(rng, every, count):
    span = (count - 1) * every
    year = rng.choice([2000, 2003, 2004, 2023, 2024, 2024, 2027, 2028, rng.randint(2001, 2060)])
    month = rng.choice([1, 2, 2, 3, rng.randint(1, 12), rng.randint(1, 12)])
    wanted = rng.choice([31, 31, 31, 31, 30, 30, 30, 29, 29, 28, 28, 1, rng.randint(2, 27), rng.randint(2, 27)])
    first = _month(date(year, month, 1), 0, wanted)
    while first.year * 12 + first.month - 1 + span >= 2100 * 12 - 2:
        first = _month(first, -12 * rng.randint(1, 5))
    while True:
        back = rng.choice([0, 1, 1, 1, 2, 3, rng.randint(1, 14)])
        if rng.random() < 0.3:
            back = (first.month - 2) % 12
        at = first.year * 12 + first.month - 1 - back
        if at < 2000 * 12:
            first = _month(first, 12)
            continue
        start = _month(first, -back, rng.choice([31, 31, 31, 30, 30, 29, 28, 27, rng.randint(1, 26)]))
        if start < first:
            return start, first


def _money(rng, every, count):
    """(principal, rate, unit of the extra payments)"""
    if rng.random() < 0.45:
        # A period of `every` whole months gives an exact half of a cent on every odd multiple of `unit`.
        choices = [(rate, 60000 * odd // (rate * every)) for odd in (1, 3, 5, 15)
                   for rate in (10, 20, 25, 30, 40, 50, 60, 75, 100, 125, 150, 200, 250, 300, 500, 600, 750)
                   if 60000 * odd % (rate * every) == 0 and rate * 60 // odd <= 3000]
        if choices:
            rate, unit = rng.choice(choices)
            low = 10000 // (unit * count) + 1
            top = 10**9 // (unit * count)
            if low <= top:
                times = rng.randint(low, min(top, low + rng.choice([20, 500, 20000])))
                if times % 2 == 0 and times > low:
                    times -= 1
                return unit * times * count, rate, unit
    rate = rng.choice([rng.randint(1, 3000), rng.randint(200, 1500), 3000, rng.randint(1, 60) * 50])
    if rng.random() < 0.02:
        rate = 0
    principal = rng.choice([rng.randint(10000, 100000), rng.randint(10**5, 10**8), rng.randint(10**7, 10**9 - 100)])
    if count > 1 and principal % count < count // 2:
        principal += count // 2 - principal % count
    return principal, rate, 1


def _holidays(rng, dues):
    days = set()
    for _ in range(rng.choice([0, 1, 2, 3, 4])):
        day = rng.choice(dues[:24])
        for _ in range(rng.choice([1, 1, 2, 2, 3])):
            day = _open_day(day, days)
            days.add(day)
    for due in dues[:24]:
        if due.weekday() == 4 and rng.random() < 0.3:
            days |= {due, due + 3 * DAY}
        elif due.weekday() > 4 and rng.random() < 0.3:
            days.add(due + (7 - due.weekday()) * DAY)
    if rng.random() < 0.4:
        days.add(rng.choice(dues) + rng.randint(-3, 3) * DAY)
    days = sorted(day for day in days if 2000 <= day.year <= 2099)
    return rng.sample(days, min(len(days), rng.choice([6, 8, 10])))


def _extras(rng, principal, unit, count, start, dues, holidays):
    regular = max(principal // count, 1)
    extras = []

    def add(row, amount):
        due = dues[row]
        paid = _open_day(due, holidays)
        day = rng.choice([paid, paid, paid, paid - DAY, paid + DAY, due, due + DAY, due - rng.randint(1, 25) * DAY])
        day = min(max(day, start + DAY), date(2099, 12, 31))
        extras.append({"date": day.isoformat(), "amount": min(max(amount // unit, 1) * unit, 10**9)})
        if rng.random() < 0.35:
            extras.append({"date": day.isoformat(), "amount": min(max(amount // 2 // unit, 1) * unit, 10**9)})

    # Together less than the remainder of the regular part, so that the loan runs to its last payment.
    small = unit == 1 and rng.random() < 0.4
    for _ in range(rng.choice([1, 2, 3, 4])):
        add(rng.randrange(count), rng.randint(1, max(count // 12, 1) if small else 2 * regular))
    if not small and rng.random() < 0.65:
        row = rng.randrange(count // 2, count)
        add(row, rng.choice([principal, regular * (count - row), regular * max(count - row - 1, 1) + regular // 3]))
    if rng.random() < 0.3 and dues[-1].year < 2099:
        extras.append({"date": (dues[-1] + rng.randint(1, 40) * DAY).isoformat(), "amount": unit * rng.randint(1, 9)})
    rng.shuffle(extras)
    return extras


def generate(rng):
    every = rng.choice([1, 1, 1, 1, 1, 1, 2, 3, 3, 5, 6, 12])
    count = rng.choice([1, 3, 4, 7, 9, 11, 12, 13, 14, 15, 17, 18, 23, rng.randint(1, 60)])
    if every > 3:
        count = min(count, 15)
    start, first = _dates(rng, every, count)
    principal, rate, unit = _money(rng, every, count)
    dues = [_month(first, n * every) for n in range(count)]
    holidays = _holidays(rng, dues)
    extras = _extras(rng, principal, unit, count, start, dues, holidays) if rng.random() < 0.6 else []
    return {"principal": principal, "rate": rate, "start": start.isoformat(), "first_due": first.isoformat(),
            "every": every, "count": count, "holidays": [day.isoformat() for day in holidays], "extras": extras}
