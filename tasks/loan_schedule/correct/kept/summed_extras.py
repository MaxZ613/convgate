"""Dates as year, month, day tuples, extra payments summed per period, Decimal rounding."""
import datetime
from decimal import ROUND_HALF_EVEN, Context

LENGTHS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


def length(year, month):
    leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
    return 29 if month == 2 and leap else LENGTHS[month - 1]


def parse(text):
    year, month, day = text.split("-")
    return int(year), int(month), int(day)


def due_dates(first, every, count):
    year, month, wanted = first
    for _ in range(count):
        yield year, month, min(wanted, length(year, month))
        month += every
        if month > 12:
            year, month = year + 1, month - 12


def taken_on(due, holidays):
    def from_ordinal(ordinal):
        day = datetime.date.fromordinal(ordinal)
        return day.year, day.month, day.day

    def works(ordinal):
        return ordinal % 7 not in (6, 0) and from_ordinal(ordinal) not in holidays

    start = datetime.date(*due).toordinal()
    end_of_month = start + length(due[0], due[1]) - due[2]
    for ordinal in range(start, end_of_month + 1):
        if works(ordinal):
            return from_ordinal(ordinal)
    ordinal = start - 1
    while not works(ordinal):
        ordinal -= 1
    return from_ordinal(ordinal)


def day_count(one, two):
    (y1, m1, d1), (y2, m2, d2) = one, two
    if d1 == length(y1, m1):
        d1 = 30
    if (d1, d2) == (30, 31):
        d2 = 30
    return 360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)


def solve(data):
    # 60 digits are far more than needed to tell an exact half from its neighbours.
    context = Context(prec=60, rounding=ROUND_HALF_EVEN)
    holidays = {parse(text) for text in data["holidays"]}
    extras = [(parse(item["date"]), item["amount"]) for item in data["extras"]]
    balance = data["principal"]
    part = balance // data["count"]
    period_start = parse(data["start"])
    before = (0, 0, 0)
    rows = []
    dues = list(due_dates(parse(data["first_due"]), data["every"], data["count"]))
    for due in dues:
        today = taken_on(due, holidays)
        early = min(balance, sum(amount for day, amount in extras if before < day < today))
        owed = balance - early
        exact = context.divide(owed * data["rate"] * day_count(period_start, due), 10000 * 360)
        same_day = min(owed, sum(amount for day, amount in extras if day == today))
        owed -= same_day
        principal = owed if len(rows) == len(dues) - 1 else min(part, owed)
        balance = owed - principal
        rows.append({"date": "%04d-%02d-%02d" % today, "extra": early + same_day,
                     "interest": int(exact.to_integral_value(context=context)), "principal": principal,
                     "balance": balance})
        if balance == 0:
            break
        period_start, before = due, today
    return rows
