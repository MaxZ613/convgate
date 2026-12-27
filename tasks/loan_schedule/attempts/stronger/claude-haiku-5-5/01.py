import datetime as _dt
import calendar as _cal
from decimal import Decimal, ROUND_HALF_EVEN


def _parse(s):
    y, m, d = s.split("-")
    return _dt.date(int(y), int(m), int(d))


def _fmt(d):
    return "%04d-%02d-%02d" % (d.year, d.month, d.day)


def _add_months(base, months):
    total = base.year * 12 + (base.month - 1) + months
    y = total // 12
    m = total % 12 + 1
    last = _cal.monthrange(y, m)[1]
    d = min(base.day, last)
    return _dt.date(y, m, d)


def _is_working(d, holidays):
    return d.weekday() < 5 and d not in holidays


def _payment_date(due, holidays):
    if _is_working(due, holidays):
        return due
    nxt = due
    while True:
        nxt = nxt + _dt.timedelta(days=1)
        if nxt.month != due.month:
            break
        if _is_working(nxt, holidays):
            return nxt
    # next working day falls in another month: last working day before due
    prev = due
    while True:
        prev = prev - _dt.timedelta(days=1)
        if _is_working(prev, holidays):
            return prev


def _days360(d1, d2):
    y1, m1, dd1 = d1.year, d1.month, d1.day
    y2, m2, dd2 = d2.year, d2.month, d2.day
    if dd1 == _cal.monthrange(y1, m1)[1]:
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
    prev_due = start
    prev_pay = start
    result = []

    for n in range(1, count + 1):
        due = _add_months(first_due, (n - 1) * every)
        pay = _payment_date(due, holidays)

        # step 1: extras strictly after previous payment date and before this payment date
        extra_total = 0
        for ed, ea in extras:
            if prev_pay < ed < pay or (n == 1 and ed < pay and ed <= start):
                pass
        for ed, ea in extras:
            if n == 1:
                cond = ed < pay
            else:
                cond = prev_pay < ed < pay
            if cond and balance > 0:
                use = min(ea, balance)
                balance -= use
                extra_total += use

        # step 2: interest
        days = _days360(prev_due, due)
        exact = Decimal(balance) * Decimal(rate) / Decimal(10000) * Decimal(days) / Decimal(360)
        interest = int(exact.quantize(Decimal(1), rounding=ROUND_HALF_EVEN))

        # step 3: extras dated on this payment date
        for ed, ea in extras:
            if ed == pay and balance > 0:
                use = min(ea, balance)
                balance -= use
                extra_total += use

        # step 4: principal
        if n == count:
            princ = balance
        else:
            princ = min(regular, balance)
        balance -= princ

        result.append({
            "date": _fmt(pay),
            "extra": extra_total,
            "interest": interest,
            "principal": princ,
            "balance": balance,
        })

        prev_due = due
        prev_pay = pay

        if balance == 0:
            break

    return result
