"""A second reference and check, written from spec.md alone. Shares no code or method with check.py.

Days are plain numbers from a hand-made calendar, and everything stays an exact fraction except the square root, which
is good to about 30 digits.
"""
from fractions import Fraction
from math import isqrt

MONTHS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
DIGITS = 10**30


def _day_number(text):
    """Days since 2000-01-01. Every fourth year is a leap year from 2000 to 2099."""
    year, month, day = int(text[:4]) - 2000, int(text[5:7]), int(text[8:10])
    leap_day = month > 2 and year % 4 == 0
    return year * 365 + (year + 3) // 4 + sum(MONTHS[: month - 1]) + leap_day + day - 1


def _utc_day(at):
    minutes = int(at[11:13]) * 60 + int(at[14:16])  # offsets are whole minutes, so seconds can't change the day
    if at[19] != "Z":
        offset = int(at[20:22]) * 60 + int(at[23:25])
        minutes += offset if at[19] == "-" else -offset
    return _day_number(at) + minutes // 1440


def _exact(data):
    """One (difference, variance) pair of fractions per day, or None where the entry is null."""
    days = [(_utc_day(event["at"]), event["value"]) for event in data["events"]]
    totals = [(day, sum(value for other, value in days if other == day)) for day in {day for day, _ in days}]
    for d in range(_day_number(data["first_day"]), _day_number(data["last_day"]) + 1):
        today = [total for day, total in totals if day == d]
        baseline = [total for day, total in totals if 1 <= d - day <= data["lookback"]]
        n = len(baseline)
        if not today or n < 2:
            yield None
            continue
        # n times each distance from the mean, so everything stays an integer until the division.
        spread = sum((n * total - sum(baseline)) ** 2 for total in baseline)
        yield (today[0] - Fraction(sum(baseline), n), Fraction(spread, n * n * (n - 1))) if spread else None


def _entries(data):
    for entry in _exact(data):
        if entry is None:
            yield None
        else:
            difference, variance = entry
            # sqrt(p / q) = sqrt(p * q) / q
            root = Fraction(isqrt(variance.numerator * variance.denominator * DIGITS**2), variance.denominator * DIGITS)
            yield difference / root


def reference(data):
    return [None if entry is None else float(entry) for entry in _entries(data)]


def check(data, output):
    """Why `output` is wrong, or None."""
    entries = list(_entries(data))
    if not isinstance(output, list) or len(output) != len(entries):
        return "wrong number of entries"
    for i, (got, want) in enumerate(zip(output, entries)):
        if got is None or want is None:
            if got is not want:
                return f"entry {i}: null in only one of the two"
        elif isinstance(got, bool) or not isinstance(got, (int, float)) or got in (float("inf"), float("-inf")) or got != got:
            return f"entry {i}: not a number"
        elif abs(Fraction(got) - want) > Fraction(1, 10**6) * max(1, abs(want)):
            return f"entry {i}: too far off"
    return None
