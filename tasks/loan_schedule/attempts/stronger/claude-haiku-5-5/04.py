from datetime import date, timedelta
from fractions import Fraction
import calendar


def _parse(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def _add_months(d, months, anchor_day):
    total = d.month - 1 + months
    y = d.year + total // 12
    m = total % 12 + 1
    last = calendar.monthrange(y, m)[1]
    return date(y, m, min(anchor_day, last))


def _is_working(d, holidays):
    return d.weekday() < 5 and d not in holidays


def _payment_date(due, holidays):
    if _is_working(due, holidays):
        return due
    nxt = due
    while True:
        nxt = nxt + timedelta(days=1)
        if _is_working(nxt, holidays):
            break
    if (nxt.year, nxt.month) != (due.year, due.month):
        prv = due
        while True:
            prv = prv - timedelta(days=1)
            if _is_working(prv, holidays):
                break
        return prv
    return nxt


def _days360(d1, d2):
    y1, m1, dd1 = d1.year, d1.month, d1.day
    y2, m2, dd2 = d2.year, d2.month, d2.day
    last1 = calendar.monthrange(y1, m1)[1]
    if dd1 == last1:
        dd1 = 30
    if dd2 == 31 and dd1 == 30:
        dd2 = 30
    return 360 * (y2 - y1) + 30 * (m2 - m1) + (dd2 - dd1)


def _round_half_even(x):
    # x is a Fraction >= 0
    n = x.numerator
    d = x.denominator
    q, r = divmod(n, d)
    twice = 2 * r
    if twice > d or (twice == d and q % 2 == 1):
        q += 1
    return q


def solve(data):
    principal = int(data["principal"])
    rate = int(data["rate"])
    start = _parse(data["start"])
    first_due = _parse(data["first_due"])
    every = int(data["every"])
    count = int(data["count"])
    holidays = set(_parse(h) for h in data.get("holidays", []))
    extras = [(_parse(e["date"]), int(e["amount"])) for e in data.get("extras", [])]

    anchor_day = first_due.day
    regular = principal // count

    balance = principal
    result = []

    prev_due = start
    prev_pay = None  # None means no previous payment yet

    for n in range(1, count + 1):
        due = _add_months(first_due, (n - 1) * every, anchor_day)
        pay = _payment_date(due, holidays)

        # Step 1: extras after previous payment date, before this payment date
        extra_total = 0
        for ed, ea in extras:
            after_prev = (prev_pay is None) or (ed > prev_pay)
            if after_prev and ed < pay:
                use = min(ea, balance)
                balance -= use
                extra_total += use

        # Step 2: interest on remaining balance over the period
        days = _days360(prev_due, due)
        interest_exact = Fraction(balance * rate * days, 10000 * 360)
        interest = _round_half_even(interest_exact)

        # Step 3: extras dated on this payment date
        for ed, ea in extras:
            if ed == pay:
                use = min(ea, balance)
                balance -= use
                extra_total += use

        # Step 4: principal part
        if n == count:
            princ = balance
        else:
            princ = min(regular, balance)
        balance -= princ

        result.append({
            "date": pay.isoformat(),
            "extra": int(extra_total),
            "interest": int(interest),
            "principal": int(princ),
            "balance": int(balance),
        })

        prev_due = due
        prev_pay = pay

        if balance == 0:
            break

    return result
