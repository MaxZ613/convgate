import datetime as _dt
from decimal import Decimal, ROUND_HALF_EVEN


def _last_day(y, m):
    if m == 12:
        nxt = _dt.date(y + 1, 1, 1)
    else:
        nxt = _dt.date(y, m + 1, 1)
    return (nxt - _dt.timedelta(days=1)).day


def _add_months(d, months, anchor_day):
    total = d.year * 12 + (d.month - 1) + months
    y = total // 12
    m = total % 12 + 1
    day = min(anchor_day, _last_day(y, m))
    return _dt.date(y, m, day)


def _is_working(d, holidays):
    return d.weekday() < 5 and d not in holidays


def _payment_date(due, holidays):
    if _is_working(due, holidays):
        return due
    nxt = due
    while True:
        nxt = nxt + _dt.timedelta(days=1)
        if nxt.month != due.month and nxt.year == due.year or nxt.month != due.month or nxt.year != due.year:
            # next working day falls in another month: use last working day before due
            break
        if _is_working(nxt, holidays):
            return nxt
    prv = due
    while True:
        prv = prv - _dt.timedelta(days=1)
        if _is_working(prv, holidays):
            return prv


def _days360(d1, d2):
    y1, m1, dd1 = d1.year, d1.month, d1.day
    y2, m2, dd2 = d2.year, d2.month, d2.day
    if dd1 == _last_day(y1, m1):
        dd1 = 30
    if dd2 == 31 and dd1 == 30:
        dd2 = 30
    return 360 * (y2 - y1) + 30 * (m2 - m1) + (dd2 - dd1)


def solve(data):
    principal = int(data["principal"])
    rate = int(data["rate"])
    start = _dt.date.fromisoformat(data["start"])
    first_due = _dt.date.fromisoformat(data["first_due"])
    every = int(data["every"])
    count = int(data["count"])
    holidays = set(_dt.date.fromisoformat(h) for h in data.get("holidays", []))
    extras = []
    for e in data.get("extras", []):
        extras.append((_dt.date.fromisoformat(e["date"]), int(e["amount"])))
    anchor = first_due.day

    reg_principal = principal // count

    # Build the due dates and payment dates
    dues = []
    pdates = []
    for n in range(1, count + 1):
        due = _add_months(first_due, (n - 1) * every, anchor)
        dues.append(due)
        pdates.append(_payment_date(due, holidays))

    balance = principal
    result = []
    prev_due = start
    prev_pdate = None

    for idx in range(count):
        due = dues[idx]
        pdate = pdates[idx]
        if prev_pdate is None:
            # extras dated before this payment date
            window_lo = None
        else:
            window_lo = prev_pdate

        extra_total = 0
        # step 1
        for (ed, amt) in sorted(extras):
            if window_lo is None:
                if ed < pdate:
                    take = min(amt, balance)
                    balance -= take
                    extra_total += take
            else:
                if window_lo < ed < pdate:
                    take = min(amt, balance)
                    balance -= take
                    extra_total += take

        # step 2: interest
        days = _days360(prev_due, due)
        interest_exact = Decimal(balance) * Decimal(rate) / Decimal(10000) * Decimal(days) / Decimal(360)
        interest = int(interest_exact.quantize(Decimal(1), rounding=ROUND_HALF_EVEN))

        # step 3: extras on this payment date
        for (ed, amt) in sorted(extras):
            if ed == pdate:
                take = min(amt, balance)
                balance -= take
                extra_total += take

        # step 4: principal
        if idx == count - 1:
            princ = balance
        else:
            princ = min(reg_principal, balance)
        balance -= princ

        result.append({
            "date": pdate.isoformat(),
            "extra": int(extra_total),
            "interest": int(interest),
            "principal": int(princ),
            "balance": int(balance),
        })

        prev_due = due
        prev_pdate = pdate
        if balance == 0:
            break

    return result
