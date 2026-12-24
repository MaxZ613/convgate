"""A second reference and check, written from spec.md alone. Shares no code or method with check.py.

Dates are plain numbers from a hand-made calendar. All payment dates are fixed first; then every extra payment is put at
the payment it belongs to, and the balance runs through one list of events.
"""
from bisect import bisect_left
from decimal import ROUND_HALF_EVEN, Context, Decimal

MONTHS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
EXACT = Context(prec=60)


def _length(month):
    """Days in a month, given as months since January 2000. Every fourth year is a leap year from 2000 to 2099."""
    return MONTHS[month % 12] + (month % 48 == 1)


def _split(text):
    year, month, day = map(int, text.split("-"))
    return (year - 2000) * 12 + month - 1, day


def _number(month, day):
    """Days since 2000-01-01, which was a Saturday."""
    years = month // 12
    return years * 365 + (years + 3) // 4 + sum(_length(m) for m in range(years * 12, month)) + day - 1


def _taken(month, day, holidays):
    """The day of the month on which a payment due on `day` is taken."""
    working = [d for d in range(1, _length(month) + 1)
               if _number(month, d) % 7 > 1 and (month, d) not in holidays]
    later = [d for d in working if d >= day]
    return later[0] if later else working[-1]


def reference(data):
    holidays = {_split(text) for text in data["holidays"]}
    first_month, first_day = _split(data["first_due"])
    dues = [_split(data["start"])]
    for month in range(first_month, first_month + data["count"] * data["every"], data["every"]):
        dues.append((month, min(first_day, _length(month))))
    taken = [(month, _taken(month, day, holidays)) for month, day in dues[1:]]

    early, same_day = [0] * (len(taken) + 1), [0] * (len(taken) + 1)
    for extra in data["extras"]:
        when = _split(extra["date"])
        place = bisect_left(taken, when)
        (same_day if when in taken else early)[place] += extra["amount"]

    left, rows = data["principal"], []
    part = (data["principal"] - data["principal"] % data["count"]) // data["count"]
    for i, (month, day) in enumerate(taken):
        (month1, day1), (month2, day2) = dues[i], dues[i + 1]
        at_end = day1 == _length(month1)
        days = 30 * (month2 - month1) + day2 - (30 if at_end else day1)
        if day2 == 31 and (at_end or day1 == 30):
            days -= 1
        after_early = max(left - early[i], 0)
        yearly = EXACT.multiply(Decimal(after_early * days), Decimal(data["rate"]))
        interest = EXACT.divide(yearly, Decimal(3600000)).quantize(Decimal(1), rounding=ROUND_HALF_EVEN)
        after_extras = max(after_early - same_day[i], 0)
        end = 0 if i == len(taken) - 1 else max(after_extras - part, 0)
        text = f"{2000 + month // 12}-{month % 12 + 1:02}-{day:02}"
        rows.append((text, left - after_extras, int(interest), after_extras - end, end))
        left = end
    names = ("date", "extra", "interest", "principal", "balance")
    last = [row[-1] for row in rows].index(0)
    return [dict(zip(names, row)) for row in rows[: last + 1]]


def check(data, output):
    """Why `output` is wrong, or None."""
    expected = reference(data)
    if not isinstance(output, list) or len(output) != len(expected):
        return "wrong number of payments"
    for i, row in enumerate(output):
        if not isinstance(row, dict) or sorted(row) != sorted(expected[i]):
            return f"payment {i}: wrong keys"
        if any(isinstance(value, (bool, float)) for value in row.values()) or row != expected[i]:
            return f"payment {i}: wrong value"
    return None
