"""Truth inputs: mostly small and close to the boundaries. No grader sees them."""
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction
from math import gcd

DAY = timedelta(days=1)
FIRST, LAST = date(2000, 1, 1), date(2099, 12, 31)  # the dates an input may hold


def generate(rng):
    """One input. `rng` is a random.Random."""
    return rng.choice([_ends, _ends, _clamped, _halves, _extras, _extras, _moved_back, _early, _plain, _large])(rng)


def _month_later(day, months, wanted):
    years, month = divmod(day.month - 1 + months, 12)
    year = day.year + years
    return date(year, month + 1, min(wanted, monthrange(year, month + 1)[1]))


def _first_due(rng):
    """Any day, but often one near a month's end."""
    year, month = rng.randint(2001, 2038), rng.choice([1, 1, 2, 2, 3, 4, 6, 8, 10, 11, 12])
    end = monthrange(year, month)[1]
    return date(year, month, rng.choice([end, end, end - 1, min(end, 30), rng.randint(1, end), rng.randint(1, end)]))


def _input(rng, first_due, count, every=None, start=None, principal=None, rate=None, extras=(), holidays=None):
    every = every or rng.choice([1, 1, 1, 2, 3, 6, 11, 12])
    while _month_later(first_due, every * (count - 1), 1).year > 2099:
        count -= 1
    dues = [_month_later(first_due, every * n, first_due.day) for n in range(count)]
    if holidays is None:
        # Around the due dates, so that a move is stopped or gets longer, sometimes into the next month.
        near = {rng.choice(dues) + rng.randint(-2, 3) * DAY for _ in range(rng.choice([0, 2, 6, 10]))}
        holidays = [day for day in near if FIRST <= day <= LAST]
    holidays = [day.isoformat() for day in sorted(holidays)]
    rng.shuffle(holidays)
    start = start or _start(rng, first_due)
    data = {
        "principal": principal or rng.randint(10000, 200000),
        "rate": rng.choice([0, 1, 360, 600, 1200, 2400, 3000, rng.randint(1, 3000)]) if rate is None else rate,
        "start": start.isoformat(), "first_due": first_due.isoformat(), "every": every, "count": count,
        "holidays": holidays, "extras": [],
    }
    for when, amount in extras:
        when = when(dues) if callable(when) else when
        data["extras"].append({"date": min(max(when, start + DAY), LAST).isoformat(), "amount": amount})
    rng.shuffle(data["extras"])
    return data


def _start(rng, first_due):
    """Often a month's end, also the end of February, or the day before the first due date."""
    kind = rng.random()
    if kind < 0.4:
        return date(first_due.year, first_due.month, 1) - DAY
    if kind < 0.6:
        return _month_later(first_due, -rng.randint(1, 3), first_due.day)
    return first_due - rng.choice([1, 2, rng.randint(1, 70), rng.randint(1, 400)]) * DAY


def _near_a_payment(rng):
    """A date on or next to a due date, which is often the payment date, and otherwise shows which of the two counts."""
    place, off = rng.random(), rng.choice([-3, -2, -1, 0, 0, 0, 0, 1, 2, 3])
    return lambda dues: dues[int(place * len(dues))] + off * DAY


def _ends(rng):
    """Due dates near month ends: clamping, moves back into the month, and the day count's own rules."""
    extras = [(_near_a_payment(rng), rng.randint(1, 5000)) for _ in range(rng.choice([0, 0, 1]))]
    return _input(rng, _first_due(rng), rng.randint(1, 10), extras=extras)


def _clamped(rng):
    """Due on the 29th to 31st and through a February, so a short month is followed by longer ones."""
    first = date(rng.randint(2001, 2038), rng.choice([1, 12]), rng.choice([29, 30, 31, 31]))
    return _input(rng, first, rng.randint(3, 8), every=rng.choice([1, 1, 2]), rate=rng.choice([600, 1200, 3000]))


def _halves(rng):
    """Interest that ends in exactly half a cent: at 12 % a month's interest is a hundredth of the balance."""
    count = rng.randint(1, 8)
    part = rng.randint(200, 2000) * 50
    first = _first_due(rng).replace(day=rng.randint(1, 28))
    rate = rng.choice([600, 1200, 1200, 2400])
    return _input(rng, first, count, every=rng.choice([1, 1, 3]), start=_month_later(first, -1, first.day),
                  principal=part * count, rate=rate)


def _extras(rng):
    """Extra payments on and next to due dates and payment dates."""
    count = rng.randint(1, 6)
    extras = [(_near_a_payment(rng), rng.choice([1, 100, rng.randint(1, 30000)])) for _ in range(rng.randint(1, 5))]
    return _input(rng, _first_due(rng), count, extras=extras, rate=rng.choice([500, 1000, 1200, 3000]))


def _moved_back(rng):
    """First due on a weekend at a month's end, with extra payments from the Friday before to the Monday after."""
    first = date(2024, 1, 1)
    while first.weekday() < 5 or (first + (7 - first.weekday()) * DAY).month == first.month:
        first = date(rng.randint(2001, 2038), rng.randint(1, 12), rng.randint(27, 28)) + rng.randint(0, 3) * DAY
    friday = first - (first.weekday() - 4) * DAY
    extras = [(friday + rng.choice([0, 0, 0, 1, 2, 3]) * DAY, rng.randint(1, 5000)) for _ in range(rng.randint(1, 3))]
    return _input(rng, first, rng.randint(2, 5), extras=extras, rate=rng.choice([600, 1200, 3000]), holidays=[])


def _early(rng):
    """Extra payments that end the loan early, some of them exactly, and more of them than are needed."""
    count = rng.randint(2, 6)
    part = rng.randint(3000, 30000)
    principal = max(10000, part * count + rng.randint(0, count - 1))
    exact = principal - rng.randint(0, count) * (principal // count)
    amounts = rng.choice([[max(1, exact)], [max(1, exact + rng.choice([-1, 1]))], [principal * 2, 500],
                          [principal // 2, principal // 2, principal // 2]])
    extras = [(_near_a_payment(rng), amount) for amount in amounts]
    return _input(rng, _first_due(rng), count, principal=principal, extras=extras, rate=rng.choice([0, 1000, 3000]))


def _plain(rng):
    """No extra payments or holidays."""
    return _input(rng, _first_due(rng), rng.randint(1, 12), holidays=[])


def _large(rng):
    """The biggest sizes the spec allows, and both ends of the calendar."""
    count, every = rng.choice([24, 60]), rng.choice([1, 1, 12])
    first = rng.choice([date(2000, 1, 2), date(2000, 1, 31), date(2099, 12, 31), date(2099, 12, 31), _first_due(rng)])
    start = date(2000, 1, 1) if first.year == 2000 or rng.random() < 0.3 else None
    extras = [(_near_a_payment(rng), rng.randint(1, 30000000)) for _ in range(rng.randint(10, 20))]
    return _input(rng, first, 1 if first.year == 2099 else count, every=every, start=start,
                  principal=rng.randint(900000000, 1000000000), rate=rng.randint(2000, 3000), extras=extras)


# For the gap of docs/truth-gaps.md, after the inputs of `generate`.
# Interest worked out in ways that are not exact: floats in several orders, and a decimal that is cut off after 28 digits.
INEXACT = [
    lambda balance, rate, days: balance * (rate / 10000) * (days / 360),
    lambda balance, rate, days: balance * (rate / 10000) * days / 360,
    lambda balance, rate, days: balance * (rate / 10000 / 360) * days,
    lambda balance, rate, days: balance * rate / 10000 * days / 360,
    lambda balance, rate, days: balance * (Decimal(rate) / 10000) * (Decimal(days) / 360),
]


def _inexact_halves(rng):
    """One payment, the first or a later one, whose interest is exactly half a cent, at any rate and for any number of days. In half of the inputs
    one of the INEXACT ways gets that payment wrong; the others have any exact half."""
    wrong = rng.choice(INEXACT) if rng.random() < 0.5 else None
    while True:
        count = rng.choice([1, 1, 2, 3, rng.randint(4, 12), rng.randint(13, 60)])
        rate = rng.choice([25 * rng.randint(1, 120), 25 * rng.randint(1, 120), 5 * rng.randint(1, 600), rng.randint(1, 3000)])
        first_due = _first_due(rng)
        start = _month_later(first_due, -rng.randint(1, 3), first_due.day) if rng.random() < 0.6 else first_due - rng.randint(20, 200) * DAY
        holidays = {first_due + rng.randint(-2, 3) * DAY for _ in range(rng.choice([0, 0, 2]))}
        data = _input(rng, first_due, count, start=start, rate=rate, holidays=holidays)
        dues = [start] + [_month_later(first_due, data["every"] * n, first_due.day) for n in range(data["count"])]
        n = rng.choice([1, rng.randint(1, data["count"])])
        days = _days(dues[n - 1], dues[n])
        step = 3600000 // gcd(rate * days, 3600000)
        if step % 2:
            continue  # this rate and these days never give an exact half
        # The balances that give one are the odd multiples of step / 2.
        top = rng.choice([10 ** 5, 10 ** 6, 10 ** 7, 10 ** 9])
        for _ in range(200):
            balance = step // 2 * (2 * rng.randint(0, top // step) + 1)
            if wrong is None or round(wrong(balance, rate, days)) != round(Fraction(balance * rate * days, 3600000)):
                break
        else:
            continue
        # The principal of which `balance` is left when payment n comes.
        part, rest = divmod(balance, data["count"] - n + 1)
        data["principal"] = part * data["count"] + rest
        extras = []
        if n == 1 and rng.random() < 0.3:  # an extra payment before the first one brings the balance there
            extras.append((start + rng.randint(1, 3) * DAY, rng.randint(1, 20000)))
            data["principal"] = balance + extras[0][1]
        for due in rng.sample(dues[n + 1:], min(len(dues) - n - 1, rng.choice([0, 0, 1, 3]))):  # later ones change nothing before it
            extras.append((due + rng.randint(-3, 3) * DAY, rng.randint(1, max(1, part))))
        data["extras"] = [{"date": min(when, LAST).isoformat(), "amount": amount} for when, amount in extras]
        rng.shuffle(data["extras"])
        if 10000 <= data["principal"] <= 10 ** 9:
            return data


def _days(one, two):
    """Interest days between two dates."""
    from_day = 30 if (one + DAY).day == 1 else one.day
    to_day = 30 if two.day == 31 and from_day == 30 else two.day
    return 360 * (two.year - one.year) + 30 * (two.month - one.month) + to_day - from_day


GAPS = [("inexact_halves", 150, _inexact_halves)]
