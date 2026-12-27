import datetime as _dt
from decimal import Decimal, ROUND_HALF_EVEN


def _parse(s):
    y, m, d = s.split("-")
    return _dt.date(int(y), int(m), int(d))


def _fmt(d):
    return "%04d-%02d-%02d" % (d.year, d.month, d.day)


def _add_months(base, months):
    total = base.year * 12 + (base.month - 1) + months
    y, m = divmod(total, 12)
    m += 1
    # last day of month
    if m == 12:
        last = 31
    else:
        last = (_dt.date(y, m + 1, 1) - _dt.timedelta(days=1)).day
    day = min(base.day, last)
    return _dt.date(y, m, day)


def _last_day(d):
    return (d + _dt.timedelta(days=1)).month != d.month


def _is_working(d, holidays):
    return d.weekday() < 5 and d not in holidays


def _payment_date(due, holidays):
    d = due
    if _is_working(d, holidays):
        return d
    n = d + _dt.timedelta(days=1)
    while not _is_working(n, holidays):
        n += _dt.timedelta(days=1)
    if (n.year, n.month) != (due.year, due.month):
        p = due - _dt.timedelta(days=1)
        while not _is_working(p, holidays):
            p -= _dt.timedelta(days=1)
        return p
    return n


def _days360(d1, d2):
    y1, m1, dd1 = d1.year, d1.month, d1.day
    y2, m2, dd2 = d2.year, d2.month, d2.day
    if _last_day(d1):
        dd1 = 30
    if dd2 == 31 and dd1 == 30:
        dd2 = 30
    return 360 * (y2 - y1) + 30 * (m2 - m1) + (dd2 - dd1)


def solve(data):
    principal = int(data["principal"])
    rate = int(data["rate"])
    start = _parse(data["start"])
    first_due = _parse(data["first_due"])
    every = int(data["every"])
    count = int(data["count"])
    holidays = set(_parse(h) for h in data.get("holidays", []))
    extras = [(_parse(e["date"]), int(e["amount"])) for e in data.get("extras", [])]

    regular = principal // count

    balance = principal
    result = []
    prev_due = None
    prev_pay = None  # payment date of previous payment
    used_extra_idx = set()

    for n in range(1, count + 1):
        due = _add_months(first_due, (n - 1) * every)
        pay = _payment_date(due, holidays)
        period_start = start if n == 1 else prev_due
        period_from_due = period_start

        extra_sum = 0

        # step 1: extras after previous payment date and before this payment date
        if n == 1:
            lo = None
        else:
            lo = prev_pay
        for i, (ed, ea) in enumerate(extras):
            if lo is None:
                cond = ed < pay
            else:
                cond = lo < ed < pay
            if cond and balance > 0:
                use = min(ea, balance)
                balance -= use
                extra_sum += use

        # step 2: interest
        days = _days360(period_from_due, due)
        exact = Decimal(balance) * Decimal(rate) / Decimal(10000) * Decimal(days) / Decimal(360)
        interest = int(exact.quantize(Decimal(1), rounding=ROUND_HALF_EVEN))

        # step 3: extras on payment date
        for ed, ea in extras:
            if ed == pay and balance > 0:
                use = min(ea, balance)
                balance -= use
                extra_sum += use

        # step 4: principal
        if n == count:
            princ = balance
        else:
            princ = min(regular, balance)
        balance -= princ

        result.append({
            "date": _fmt(pay),
            "extra": int(extra_sum),
            "interest": int(interest),
            "principal": int(princ),
            "balance": int(balance),
        })

        prev_due = due
        prev_pay = pay

        if balance == 0:
            break

    return result
