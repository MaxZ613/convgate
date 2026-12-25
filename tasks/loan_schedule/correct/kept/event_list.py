"""All payments and extra payments in one sorted list of events that is played back."""
import calendar
from datetime import date, timedelta
from fractions import Fraction

EXTRA_BEFORE, INTEREST, EXTRA_SAME_DAY, PRINCIPAL = range(4)


def add_months(day, months):
    years, month0 = divmod(day.month - 1 + months, 12)
    year, month = day.year + years, month0 + 1
    return day.replace(year=year, month=month, day=min(day.day, calendar.monthrange(year, month)[1]))


def shift(day, step, off):
    while day.weekday() in (calendar.SATURDAY, calendar.SUNDAY) or day.isoformat() in off:
        day += timedelta(days=step)
    return day


def days_30_360(a, b):
    end_of_month = (a + timedelta(days=1)).day == 1
    d1 = 30 if end_of_month else a.day
    d2 = 30 if b.day == 31 and d1 == 30 else b.day
    return (b.year * 360 + b.month * 30 + d2) - (a.year * 360 + a.month * 30 + d1)


def solve(data):
    off = frozenset(data["holidays"])
    first_due = date.fromisoformat(data["first_due"])
    dues = [add_months(first_due, n * data["every"]) for n in range(data["count"])]
    starts = [date.fromisoformat(data["start"])] + dues[:-1]
    paid = []
    for due in dues:
        later = shift(due, 1, off)
        paid.append(later if (later.year, later.month) == (due.year, due.month) else shift(due, -1, off))
    paid_set = set(paid)

    events = []
    for n, day in enumerate(paid):
        events.append((day, INTEREST, n))
        events.append((day, PRINCIPAL, n))
    for item in data["extras"]:
        day = date.fromisoformat(item["date"])
        events.append((day, EXTRA_SAME_DAY if day in paid_set else EXTRA_BEFORE, item["amount"]))
    events.sort()

    balance = data["principal"]
    regular = balance // data["count"]
    yearly = Fraction(data["rate"], 10000)
    rows = []
    extra = interest = 0
    for day, kind, value in events:
        if kind == INTEREST:
            interest = round(balance * yearly * Fraction(days_30_360(starts[value], dues[value]), 360))
        elif kind == PRINCIPAL:
            last = value == data["count"] - 1
            principal = balance if last or balance < regular else regular
            balance -= principal
            rows.append({"date": day.isoformat(), "extra": extra, "interest": interest, "principal": principal,
                         "balance": balance})
            extra = 0
            if not balance:
                break
        else:
            used = min(value, balance)
            balance -= used
            extra += used
    return rows
