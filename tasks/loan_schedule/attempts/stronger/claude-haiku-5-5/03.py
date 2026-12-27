from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_EVEN


def _parse(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def _add_months(d0, months, day):
    total = d0.year * 12 + (d0.month - 1) + months
    y, m = divmod(total, 12)
    m += 1
    # last day of month
    if m == 12:
        last = date(y, 12, 31)
    else:
        last = date(y, m + 1, 1) - timedelta(days=1)
    dd = min(day, last.day)
    return date(y, m, dd)


def _is_last_day(d):
    return (d + timedelta(days=1)).month != d.month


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
    extras = [(_parse(e["date"]), int(e["amount"])) for e in data.get("extras", [])]

    day0 = first_due.day

    def is_working(d):
        return d.weekday() < 5 and d not in holidays

    def pay_date(due):
        d = due
        while not is_working(d):
            d += timedelta(days=1)
        if d.month != due.month or d.year != due.year:
            d = due
            while not is_working(d):
                d -= timedelta(days=1)
        return d

    reg_principal = principal // count

    result = []
    balance = principal
    prev_pay = None  # previous payment date (None => start-based window)
    prev_due = start
    used_extras_before = set()  # indices of extras already consumed by window logic

    # Sort extras by date; process with a pointer
    extras_sorted = sorted(enumerate(extras), key=lambda t: t[1][0])
    ptr = 0
    n_ex = len(extras_sorted)

    def take_extras_upto(lower_exclusive, upper_inclusive_or_exclusive, inclusive):
        # returns total applied from extras with date in window; applies to balance
        nonlocal balance, ptr
        total = 0
        while ptr < n_ex:
            idx, (ed, amt) = extras_sorted[ptr]
            if inclusive:
                if ed <= upper_inclusive_or_exclusive:
                    pass
                else:
                    break
            else:
                if ed < upper_inclusive_or_exclusive:
                    pass
                else:
                    break
            ptr += 1
            if lower_exclusive is not None and ed <= lower_exclusive:
                continue
            if balance <= 0:
                continue
            use = min(amt, balance)
            balance -= use
            total += use
        return total

    for n in range(1, count + 1):
        if balance <= 0:
            break
        due = _add_months(first_due, (n - 1) * every, day0)
        pdate = pay_date(due)

        # Step 1: extras strictly after previous payment date, strictly before this payment date.
        # Extras dated on previous payment date were already applied at step 3 of previous iteration.
        lower = prev_pay  # exclusive lower bound
        if lower is None:
            # for first payment: all extras dated before payment date (start is exclusive anyway, all > start)
            extra_total = take_extras_upto(None, pdate, inclusive=False)
        else:
            extra_total = take_extras_upto(lower, pdate, inclusive=False)

        # Step 2: interest
        days = _days360(prev_due, due)
        interest_exact = Decimal(balance) * Decimal(rate) / Decimal(10000) * Decimal(days) / Decimal(360)
        interest = int(interest_exact.quantize(Decimal(1), rounding=ROUND_HALF_EVEN))

        # Step 3: extras on this payment date
        extra_total += take_extras_upto(pdate - timedelta(days=1), pdate, inclusive=True)

        # Step 4: principal
        if n == count:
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

        prev_pay = pdate
        prev_due = due

    return result
