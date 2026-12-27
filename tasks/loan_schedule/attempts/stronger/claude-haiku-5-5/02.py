import datetime as _dt
from decimal import Decimal, ROUND_HALF_EVEN


def _parse(s):
    y, m, d = s.split("-")
    return _dt.date(int(y), int(m), int(d))


def _fmt(d):
    return d.strftime("%Y-%m-%d")


def _add_months(d, months, anchor_day):
    total = d.year * 12 + (d.month - 1) + months
    y, m0 = divmod(total, 12)
    m = m0 + 1
    # last day of month
    if m == 12:
        last = _dt.date(y, 12, 31).day
    else:
        last = (_dt.date(y, m + 1, 1) - _dt.timedelta(days=1)).day
    day = min(anchor_day, last)
    return _dt.date(y, m, day)


def _is_last_day(d):
    return (d + _dt.timedelta(days=1)).month != d.month


def _days360(d1, d2):
    y1, m1, dd1 = d1.year, d1.month, d1.day
    y2, m2, dd2 = d2.year, d2.month, d2.day
    if _is_last_day(d1):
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
    extras = sorted(
        ((_parse(e["date"]), int(e["amount"])) for e in data.get("extras", [])),
        key=lambda t: t[0],
    )
    anchor_day = first_due.day

    def is_working(d):
        return d.weekday() < 5 and d not in holidays

    def pay_date(due):
        d = due
        while not is_working(d):
            d = d + _dt.timedelta(days=1)
        if d.month != due.month or d.year != due.year:
            d = due
            while not is_working(d):
                d = d - _dt.timedelta(days=1)
        return d

    reg_principal = principal // count
    balance = principal
    result = []
    prev_due = start
    prev_pay = None
    ei = 0
    n_extras = len(extras)

    for n in range(1, count + 1):
        if balance <= 0:
            break
        due = _add_months(first_due, (n - 1) * every, anchor_day)
        pdate = pay_date(due)

        # Step 1: extras after previous payment date, before this payment date
        used_extra = 0
        if prev_pay is None:
            while ei < n_extras and extras[ei][0] < pdate:
                amt = extras[ei][1]
                take = min(amt, balance)
                balance -= take
                used_extra += take
                ei += 1
        else:
            while ei < n_extras and extras[ei][0] <= prev_pay:
                ei += 1
            while ei < n_extras and extras[ei][0] < pdate:
                amt = extras[ei][1]
                take = min(amt, balance)
                balance -= take
                used_extra += take
                ei += 1

        # Step 2: interest
        days = _days360(prev_due, due)
        interest_exact = Decimal(balance) * Decimal(rate) / Decimal(10000) * Decimal(days) / Decimal(360)
        interest = int(interest_exact.quantize(Decimal(1), rounding=ROUND_HALF_EVEN))

        # Step 3: extras on this payment date
        while ei < n_extras and extras[ei][0] == pdate:
            amt = extras[ei][1]
            take = min(amt, balance)
            balance -= take
            used_extra += take
            ei += 1
        # Also consume any extras dated on/before pdate not yet handled (safety)
        # (extras dated between prev_pay and pdate were handled above)

        # Step 4: principal
        if n == count:
            princ = balance
        else:
            princ = min(reg_principal, balance)
        balance -= princ

        result.append({
            "date": _fmt(pdate),
            "extra": used_extra,
            "interest": interest,
            "principal": princ,
            "balance": balance,
        })

        prev_due = due
        prev_pay = pdate

    return result
