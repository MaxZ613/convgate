"""The edge grader's inputs: the edges spec.md names, written from the spec alone before any wrong solution existed.

Edges:
- a first due date on the 31st, 30th or 29th, with a shorter month later in the schedule
- a first due date on the last day of a month shorter than 31 days, with a longer month later
- a due date on 29 February
- a due date on a weekend, and one on a holiday
- the next working day after a weekend is a holiday too
- the next working day is in the next month, so the payment moves back
- moving back meets a holiday
- a holiday on a weekend
- start on the last day of February, in a leap year and in another
- start on the 31st, and start on 28 February of a leap year, which is not the last day
- a period to the 31st, from a date 1 on the 30th or later and from an earlier one
- first_due one day after start
- a first payment that moves back to start or before it
- interest that ends on half a cent, where the even cent is below, and where it is above
- a rate of 0
- one payment
- a principal that count divides, and one that it does not
- an extra payment on a payment date, one day before it, and one day after it
- an extra payment on or after the due date and before a later payment date
- an extra payment after the last payment date
- two extra payments with the same date
- an extra payment equal to the balance, and one above it
- extra payments that bring the balance to 0 before a payment date, and others on it
- a balance left that is smaller than the regular principal part, and one equal to it
- 12 months between payments
- 60 payments, and the largest principal
"""
from calendar import monthrange
from datetime import date, timedelta
from math import gcd

DAY = timedelta(days=1)


def generate(rng):
    """One input. `rng` is a random.Random."""
    every = rng.choice([1, 1, 1, 2, 3, 6, 12])
    count = rng.choice([1, 2, 3, 4, 6, 6, 8, 12, 12, 60])
    first_due = _date(rng.randint(2022, 2029), rng.randint(1, 12), rng.choice([31, 31, 30, 29, 28, 15, 1, rng.randint(1, 28)]))
    start = _start(rng, first_due)
    rate = rng.choice([0, 100, 450, 600, 725, 1200, 3000, rng.randint(1, 3000)])
    principal = rng.choice([10000, 10**9, 120000, 1000 * count + 9000, rng.randint(10000, 10**6)])
    if rng.random() < 0.6:
        principal = _principal_for_half(rng, rate * _interest_days(start, first_due)) or principal

    dues = [_months_later(first_due, n * every) for n in range(count)]
    holidays = set()
    for due in rng.sample(dues, min(count, rng.randint(0, 3))):
        for _ in range(rng.randint(1, 2)):  # the day the payment would move to is a holiday as well
            holidays.add(_payment_date(due, holidays))
    if rng.random() < 0.5:
        due = rng.choice(dues)
        holidays.add(due + DAY * ((5 - due.weekday()) % 7))
    paid = [_payment_date(due, holidays) for due in dues]

    extras = _extras(rng, principal, start, dues, paid)
    holidays, extras = list(holidays), [extra for extra in extras if extra[0] > start]
    holidays.sort()
    rng.shuffle(holidays)
    rng.shuffle(extras)
    return {
        "principal": principal,
        "rate": rate,
        "start": start.isoformat(),
        "first_due": first_due.isoformat(),
        "every": every,
        "count": count,
        "holidays": [day.isoformat() for day in holidays],
        "extras": [{"date": day.isoformat(), "amount": amount} for day, amount in extras],
    }


def _start(rng, first_due):
    kind = rng.randrange(6)
    if kind == 0:
        return first_due - DAY
    if kind == 1:
        return _months_later(first_due, -1)
    if kind in (2, 3):  # the last day of an earlier month, or the day before it
        month = _months_later(first_due.replace(day=1), -rng.randint(0, 3))
        return month - DAY * rng.choice([1, 1, 2])
    if kind == 4:  # the last days of February
        year = first_due.year - (first_due.month < 3)
        year -= rng.choice([0, year % 4])  # as it is, or the leap year before it
        return date(year, 2, rng.choice([28, monthrange(year, 2)[1]]))
    return first_due - DAY * rng.randint(2, 100)


def _extras(rng, principal, start, dues, paid):
    """Pairs of date and amount, placed around the payment dates."""
    count, part = len(dues), principal // len(dues)
    kind = rng.random()
    if kind < 0.2:
        return []
    extras = []
    if kind < 0.65:  # bring the balance to 0, or close to it, around one payment
        n = rng.randrange(min(count, 12))
        balance = principal - n * part
        amount = balance + rng.choice([0, 0, 1, 5000, -part, -part, 1 - part, -(part // 2)])
        day = paid[n] - DAY * rng.choice([0, 0, 1])
        if amount > 1 and rng.random() < 0.3:
            extras.append((day, amount // 2))
            amount -= amount // 2
        extras.append((day, max(1, amount)))
        if rng.random() < 0.7:
            return extras
    for _ in range(rng.choice([1, 2, 3, 3, 12])):
        n = rng.randrange(count)
        day = rng.choice([paid[n], paid[n], paid[n] - DAY, paid[n] + DAY, dues[n], paid[-1] + DAY, start + DAY])
        extras.append((day, rng.choice([1, part, max(1, part // 3), rng.randint(1, 5000)])))
        if rng.random() < 0.2:
            extras.append((day, rng.randint(1, 5000)))
    return extras[:20]


def _principal_for_half(rng, factor):
    """A principal for which principal * factor / 3600000 ends on exactly one half, or None."""
    whole, half = 3600000, 1800000
    common = gcd(factor, whole)
    if factor == 0 or half % common:
        return None
    step = whole // common
    smallest = half // common * pow(factor // common, -1, step) % step
    return smallest + step * rng.randint(-(-(10000 - smallest) // step), max(1000000, 4 * step) // step)


def _interest_days(first, last):
    d1 = 30 if (first + DAY).day == 1 else first.day
    d2 = 30 if last.day == 31 and d1 == 30 else last.day
    return 360 * (last.year - first.year) + 30 * (last.month - first.month) + d2 - d1


def _date(year, month, day):
    return date(year, month, min(day, monthrange(year, month)[1]))


def _months_later(day, months):
    years, month = divmod(day.year * 12 + day.month - 1 + months, 12)
    return _date(years, month + 1, day.day)


def _payment_date(due, holidays):
    for step in DAY, -DAY:
        day = due
        while day.weekday() >= 5 or day in holidays:
            day += step
        if day.month == due.month:
            break
    return day
