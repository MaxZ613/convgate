import datetime as _dt
from decimal import Decimal, ROUND_HALF_EVEN


def _parse(s):
    y, m, d = s.split("-")
    return _dt.date(int(y), int(m), int(d))


def _fmt(d):
    return "%04d-%02d-%02d" % (d.year, d.month, d.day)


def _add_months(d, months, day_anchor):
    total = d.year * 12 + (d.month - 1) + months
    y = total // 12
    m = total % 12 + 1
    # last day of month
    if m == 12:
        last = _dt.date(y, 12, 31)
    else:
        last = _dt.date(y, m + 1, 1) - _dt.timedelta(days=1)
    day = min(day_anchor, last.day)
    return _dt.date(y, m, day)


def _is_working(d, holidays):
    return d.weekday() < 5 and d not in holidays


def _payment_date(due, holidays):
    d = due
    while not _is_working(d, holidays):
        d = d + _dt.timedelta(days=1)
    if d.month != due.month or d.year != due.year:
        d = due
        while not _is_working(d, holidays):
            d = d - _dt.timedelta(days=1)
    return d


def _days360(start, end):
    d1 = start.day
    d2 = end.day
    last1 = (start + _dt.timedelta(days=1)).month != start.month
    if last1:
        d1 = 30
    if d2 == 31 and d1 == 30:
        d2 = 30
    return 360 * (end.year - start.year) + 30 * (end.month - start.month) + (d2 - d1)


def solve(data):
    principal = int(data["principal"])
    rate = int(data["rate"])
    start = _parse(data["start"])
    first_due = _parse(data["first_due"])
    every = int(data["every"])
    count = int(data["count"])
    holidays = set(_parse(h) for h in data.get("holidays", []))
    extras = [(_parse(e["date"]), int(e["amount"])) for e in data.get("extras", [])]
    extras.sort(key=lambda x: x[0])

    anchor = first_due.day
    regular = principal // count

    balance = principal
    result = []
    prev_pay_date = start
    prev_due = start
    ei = 0
    n_extras = len(extras)

    def take_extras_before(bound_excl, low_excl, balance_now):
        nonlocal ei
        used = 0
        # extras with low_excl < date < bound_excl (low_excl None means no lower bound)
        while ei < n_extras and extras[ei][0] < bound_excl:
            dt, amt = extras[ei]
            if low_excl is None or dt > low_excl:
                take = min(amt, balance_now)
                balance_now -= take
                used += take
            ei += 1
        return balance_now, used

    # Simple approach: process extras by index with explicit date filters.
    balance = principal
    for n in range(1, count + 1):
        due = _add_months(first_due, (n - 1) * every, anchor)
        pay_date = _payment_date(due, holidays)

        extra_sum = 0
        if n == 1:
            # extras dated before this payment date
            for dt, amt in extras:
                if dt < pay_date and dt > start:
                    take = min(amt, balance)
                    balance -= take
                    extra_sum += take
        else:
            for dt, amt in extras:
                if prev_pay_date < dt < pay_date:
                    take = min(amt, balance)
                    balance -= take
                    extra_sum += take

        days = _days360(prev_due, due)
        exact = Decimal(balance) * Decimal(rate) / Decimal(10000) * Decimal(days) / Decimal(360)
        interest = int(exact.quantize(Decimal(1), rounding=ROUND_HALF_EVEN))

        for dt, amt in extras:
            if dt == pay_date:
                take = min(amt, balance)
                balance -= take
                extra_sum += take

        if n == count:
            princ = balance
        else:
            princ = min(regular, balance)
        balance -= princ

        result.append({
            "date": _fmt(pay_date),
            "extra": int(extra_sum),
            "interest": int(interest),
            "principal": int(princ),
            "balance": int(balance),
        })

        prev_pay_date = pay_date
        prev_due = due
        if balance == 0:
            break

    return result
