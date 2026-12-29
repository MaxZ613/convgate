"""Made-up programs with the slip of the gap in loan_schedule: the reference, with interest that is not worked out exactly before it is rounded."""
from datetime import date
from decimal import Decimal

from convgate.task import TASKS, load_module

right = load_module(TASKS / "loan_schedule" / "check.py")


def _solve(data, interest_of):
    """The reference, but the interest is interest_of(balance, rate, days), rounded with halves to even."""
    balance, count = data["principal"], data["count"]
    regular = balance // count
    extras = [(date.fromisoformat(extra["date"]), extra["amount"]) for extra in data["extras"]]
    before, previous_payment = date.fromisoformat(data["start"]), date.min
    answer = []
    for n, due in enumerate(right._due_dates(data), 1):
        day = right._payment_date(due, data["holidays"])
        early = min(balance, sum(amount for when, amount in extras if previous_payment < when < day))
        balance -= early
        interest = round(interest_of(balance, data["rate"], right._interest_days(before, due)))
        same_day = min(balance, sum(amount for when, amount in extras if when == day))
        balance -= same_day
        part = balance if n == count else min(regular, balance)
        balance -= part
        answer.append({"date": day.isoformat(), "extra": early + same_day, "interest": interest, "principal": part, "balance": balance})
        if balance == 0:
            break
        before, previous_payment = due, day
    return answer


def float_factors(data):
    return _solve(data, lambda balance, rate, days: balance * (rate / 10000) * (days / 360))


def float_rate_first(data):
    return _solve(data, lambda balance, rate, days: balance * (rate / 10000) * days / 360)


def float_daily_rate(data):
    return _solve(data, lambda balance, rate, days: balance * (rate / 10000 / 360) * days)


def float_left_to_right(data):
    """The formula of the spec, typed as it stands. Rarely wrong."""
    return _solve(data, lambda balance, rate, days: balance * rate / 10000 * days / 360)


def decimal_factors(data):
    return _solve(data, lambda balance, rate, days: balance * (Decimal(rate) / 10000) * (Decimal(days) / 360))


SLIPS = {"inexact_halves": [float_factors, float_rate_first, float_daily_rate, float_left_to_right, decimal_factors]}
