"""Wrong: it steps over a holiday once and then over a weekend, without looking for a holiday again."""
import calendar
from datetime import date, timedelta
from fractions import Fraction


def last_day(year, month):
    return calendar.monthrange(year, month)[1]


def due_date(first, months):
    index = first.year * 12 + first.month - 1 + months
    year, month = index // 12, index % 12 + 1
    return date(year, month, min(first.day, last_day(year, month)))


def payment_date(due, holidays):
    def closed(day):
        return day.weekday() in (5, 6) or day in holidays

    day = due
    if day in holidays:
        day += timedelta(days=1)
    while day.weekday() in (5, 6):
        day += timedelta(days=1)
    if (day.year, day.month) != (due.year, due.month):
        day = due
        while closed(day):
            day -= timedelta(days=1)
    return day


def interest_days(start, end):
    d1 = 30 if start.day == last_day(start.year, start.month) else start.day
    d2 = 30 if end.day == 31 and d1 == 30 else end.day
    return 360 * (end.year - start.year) + 30 * (end.month - start.month) + (d2 - d1)


def solve(data):
    holidays = {date.fromisoformat(text) for text in data["holidays"]}
    extras = sorted((date.fromisoformat(extra["date"]), extra["amount"]) for extra in data["extras"])
    first = date.fromisoformat(data["first_due"])
    period_start = date.fromisoformat(data["start"])
    balance = data["principal"]
    regular = data["principal"] // data["count"]
    rows = []

    for number in range(1, data["count"] + 1):
        due = due_date(first, (number - 1) * data["every"])
        pay = payment_date(due, holidays)
        used = 0
        while extras and extras[0][0] < pay:
            amount = min(extras.pop(0)[1], balance)
            balance -= amount
            used += amount
        interest = round(Fraction(balance * data["rate"] * interest_days(period_start, due), 10000 * 360))
        while extras and extras[0][0] == pay:
            amount = min(extras.pop(0)[1], balance)
            balance -= amount
            used += amount
        principal = balance if number == data["count"] else min(regular, balance)
        balance -= principal
        rows.append({"date": pay.isoformat(), "extra": used, "interest": interest, "principal": principal,
                     "balance": balance})
        if balance == 0:
            break
        period_start = due
    return rows
