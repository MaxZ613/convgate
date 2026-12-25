"""Wrong: works the regular part out again after an extra payment."""
from calendar import Calendar
from collections import Counter
from datetime import date


def plan(data):
    """{payment date: (due date before, own due date, is the last)}"""
    holidays = set(data["holidays"])
    year, month, wanted = map(int, data["first_due"].split("-"))
    before = date.fromisoformat(data["start"])
    payments = {}
    for number in range(1, data["count"] + 1):
        days = [day for day in Calendar().itermonthdates(year, month) if day.month == month]
        due = days[min(wanted, len(days)) - 1]
        working = [day for day in days if day.weekday() < 5 and day.isoformat() not in holidays]
        # With at most 10 holidays every month has a working day, so the payment never leaves the month.
        paid_on = next((day for day in working if day >= due), working[-1])
        payments[paid_on] = before, due, number == data["count"]
        before = due
        month += data["every"]
        year, month = year + (month - 1) // 12, (month - 1) % 12 + 1
    return payments


def interest_days(one, two):
    d1 = one.day if date.fromordinal(one.toordinal() + 1).month == one.month else 30
    d2 = min(two.day, 30) if d1 == 30 else two.day
    return 360 * (two.year - one.year) + 30 * (two.month - one.month) + d2 - d1


def solve(data):
    payments = plan(data)
    extras = Counter()
    for item in data["extras"]:
        extras[item["date"]] += item["amount"]

    balance = data["principal"]
    regular = balance // data["count"]
    extra = 0
    rows = []
    for ordinal in range(min(payments).toordinal(), max(payments).toordinal() + 1):
        today = date.fromordinal(ordinal)
        if not rows and not extra and today == min(payments):
            # Everything paid before the first payment date, in one go.
            extra = min(balance, sum(amount for day, amount in extras.items() if day < today.isoformat()))
            balance -= extra
        if today in payments:
            before, due, is_last = payments[today]
            owed_for = balance * data["rate"] * interest_days(before, due)
            interest = (owed_for + 1800000) // 3600000
            if owed_for % 3600000 == 1800000 and interest % 2:
                interest -= 1
        used = min(balance, extras[today.isoformat()])
        balance -= used
        extra += used
        if today in payments:
            if extra:
                regular = balance // (data["count"] - len(rows))
            principal = balance if is_last else min(regular, balance)
            balance -= principal
            rows.append({"date": today.isoformat(), "extra": extra, "interest": interest, "principal": principal,
                         "balance": balance})
            extra = 0
            if balance == 0:
                break
    return rows
