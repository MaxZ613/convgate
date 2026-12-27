from datetime import date, timedelta
from fractions import Fraction
import calendar


def _add_months(d0, months, anchor_day):
    total = d0.year * 12 + (d0.month - 1) + months
    y, m = divmod(total, 12)
    m += 1
    last = calendar.monthrange(y, m)[1]
    day = min(anchor_day, last)
    return date(y, m, day)


def _round_half_even(fr):
    # fr is a non-negative Fraction
    n = fr.numerator
    d = fr.denominator
    q, r = divmod(n, d)
    twice = 2 * r
    if twice > d:
        q += 1
    elif twice == d:
        if q % 2 == 1:
            q += 1
    return q


def _days360(d1, d2):
    dd1 = d1.day
    dd2 = d2.day
    last1 = calendar.monthrange(d1.year, d1.month)[1]
    if d1.day == last1:
        dd1 = 30
    if dd2 == 31 and dd1 == 30:
        dd2 = 30
    return 360 * (d2.year - d1.year) + 30 * (d2.month - d1.month) + (dd2 - dd1)


def solve(data):
    principal = int(data["principal"])
    rate = int(data["rate"])
    start = date.fromisoformat(data["start"])
    first_due = date.fromisoformat(data["first_due"])
    every = int(data["every"])
    count = int(data["count"])
    holidays = set(date.fromisoformat(h) for h in data.get("holidays", []))
    extras_raw = data.get("extras", [])
    extras = sorted(
        ((date.fromisoformat(e["date"]), int(e["amount"])) for e in extras_raw),
        key=lambda x: x[0],
    )

    anchor_day = first_due.day

    def is_working(d):
        return d.weekday() < 5 and d not in holidays

    def payment_date(due):
        d = due
        while not is_working(d):
            d = d + timedelta(days=1)
        if d.month != due.month or d.year != due.year:
            d = due
            while not is_working(d):
                d = d - timedelta(days=1)
        return d

    regular_principal = principal // count

    balance = principal
    prev_pay_date = None  # extras after previous payment date and before this one
    prev_due = start
    ptr = 0  # index into extras (sorted)
    n_extras = len(extras)
    result = []

    for n in range(1, count + 1):
        due = _add_months(first_due, (n - 1) * every, anchor_day)
        pay_d = payment_date(due)

        # Step 1: extras strictly after previous payment date, before this payment date
        extra_total = 0
        lower = prev_pay_date  # None means from start (exclusive of start is fine since extras > start)
        while ptr < n_extras and extras[ptr][0] < pay_d:
            ed, amt = extras[ptr]
            if lower is None or ed > lower:
                use = min(amt, balance)
                balance -= use
                extra_total += use
            ptr += 1
        # Note: extras dated on or before the previous payment date were consumed
        # at the previous payment's step 3 (or are dated before the lower bound).

        # Step 2: interest on remaining balance for whole period
        days = _days360(prev_due, due)
        interest_fr = Fraction(balance) * Fraction(rate, 10000) * Fraction(days, 360)
        interest = _round_half_even(interest_fr)

        # Step 3: extras dated on this payment date
        while ptr < n_extras and extras[ptr][0] == pay_d:
            ed, amt = extras[ptr]
            use = min(amt, balance)
            balance -= use
            extra_total += use
            ptr += 1

        # Step 4: principal part
        if n == count:
            princ = balance
        else:
            princ = min(regular_principal, balance)
        balance -= princ

        result.append({
            "date": pay_d.isoformat(),
            "extra": int(extra_total),
            "interest": int(interest),
            "principal": int(princ),
            "balance": int(balance),
        })

        prev_pay_date = pay_d
        prev_due = due

        if balance == 0:
            break

    return result
