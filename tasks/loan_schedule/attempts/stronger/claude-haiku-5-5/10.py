from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_EVEN


def _parse(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def _add_months(d0, months, anchor_day):
    total = d0.month - 1 + months
    y = d0.year + total // 12
    m = total % 12 + 1
    import calendar
    last = calendar.monthrange(y, m)[1]
    day = min(anchor_day, last)
    return date(y, m, day)


def _is_working(d, holidays):
    return d.weekday() < 5 and d not in holidays


def _payment_date(due, holidays):
    d = due
    while not _is_working(d, holidays):
        d = d + timedelta(days=1)
    if d.month != due.month or d.year != due.year:
        d = due
        while not _is_working(d, holidays):
            d = d - timedelta(days=1)
    return d


def _is_last_of_month(d):
    return (d + timedelta(days=1)).month != d.month


def _days360(a, b):
    y1, m1, d1 = a.year, a.month, a.day
    y2, m2, d2 = b.year, b.month, b.day
    if _is_last_of_month(a):
        d1 = 30
    if d2 == 31 and d1 == 30:
        d2 = 30
    return 360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)


def _interest(balance, rate, days):
    num = Decimal(balance) * Decimal(rate) * Decimal(days)
    den = Decimal(10000) * Decimal(360)
    q = num / den
    return int(q.quantize(Decimal(1), rounding=ROUND_HALF_EVEN))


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
    prev_due = start
    prev_pay = start
    ei = 0
    n = 1
    while True:
        due = _add_months(first_due, (n - 1) * every, anchor)
        pay = _payment_date(due, holidays)

        # Step 1: extras strictly after previous payment date and before this payment date
        extra_used = 0
        while ei < len(extras) and extras[ei][0] < pay and (n == 1 or extras[ei][0] > prev_pay or True):
            ed, amt = extras[ei]
            if ed > prev_pay or n == 1:
                if ed > (start if n == 1 else prev_pay):
                    use = min(amt, balance)
                    balance -= use
                    extra_used += use
            ei += 1 if True else 0
        # Note: extras are consumed in order; those before prev_pay were handled earlier.

        days = _days360(prev_due, due)
        interest = _interest(balance, rate, days)

        # Step 3: extras dated on this payment date
        while ei < len(extras) and extras[ei][0] == pay:
            amt = extras[ei][1]
            use = min(amt, balance)
            balance -= use
            extra_used += use
            ei += 1

        # Step 4: principal
        if n == count or balance <= regular:
            princ = balance
        else:
            princ = regular
        balance -= princ

        result.append({
            "date": pay.isoformat(),
            "extra": int(extra_used),
            "interest": int(interest),
            "principal": int(princ),
            "balance": int(balance),
        })

        if balance == 0:
            break
        if n >= count:
            break

        prev_due = due
        prev_pay = pay
        n += 1

    return result
