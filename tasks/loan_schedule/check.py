"""The reference answer, and the check the graders use. The answer is unique, so the check compares."""
from calendar import monthrange
from datetime import date, timedelta

DAY = timedelta(days=1)


def _due_dates(data):
    first = date.fromisoformat(data["first_due"])
    for n in range(data["count"]):
        years, month = divmod(first.month - 1 + n * data["every"], 12)
        year, month = first.year + years, month + 1
        yield date(year, month, min(first.day, monthrange(year, month)[1]))


def _payment_date(due, holidays):
    def next_working(day, step):
        while day.weekday() >= 5 or day.isoformat() in holidays:
            day += step
        return day

    after = next_working(due, DAY)
    return after if after.month == due.month else next_working(due, -DAY)


def _interest_days(one, two):
    d1, d2 = one.day, two.day
    if d1 == monthrange(one.year, one.month)[1]:
        d1 = 30
    if d2 == 31 and d1 == 30:
        d2 = 30
    return 360 * (two.year - one.year) + 30 * (two.month - one.month) + d2 - d1


def _half_even(top, bottom):
    whole, rest = divmod(top, bottom)
    return whole + (2 * rest > bottom or 2 * rest == bottom and whole % 2 == 1)


def reference(data):
    balance, count = data["principal"], data["count"]
    regular = balance // count
    extras = [(date.fromisoformat(extra["date"]), extra["amount"]) for extra in data["extras"]]
    before, previous_payment = date.fromisoformat(data["start"]), date.min
    answer = []
    for n, due in enumerate(_due_dates(data), 1):
        day = _payment_date(due, data["holidays"])
        early = min(balance, sum(amount for when, amount in extras if previous_payment < when < day))
        balance -= early
        interest = _half_even(balance * data["rate"] * _interest_days(before, due), 3600000)
        same_day = min(balance, sum(amount for when, amount in extras if when == day))
        balance -= same_day
        part = balance if n == count else min(regular, balance)
        balance -= part
        answer.append({"date": day.isoformat(), "extra": early + same_day, "interest": interest, "principal": part,
                       "balance": balance})
        if balance == 0:
            break
        before, previous_payment = due, day
    return answer


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    expected = reference(data)
    if type(output) is not list or len(output) != len(expected):
        return f"not a list of {len(expected)} payments"
    for i, (got, want) in enumerate(zip(output, expected)):
        if type(got) is not dict or got.keys() != want.keys():
            return f"payment {i}: not an object with the keys {', '.join(want)}"
        for key in want:
            if type(got[key]) is not type(want[key]) or got[key] != want[key]:  # neither 1.0 nor true is 1
                return f"payment {i}: wrong {key}, should be {want[key]}"
    return None
