from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_EVEN


def _parse(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def _add_months(d, months, anchor_day):
    total = d.year * 12 + (d.month - 1) + months
    y, m = divmod(total, 12)
    m += 1
    import calendar
    last = calendar.monthrange(y, m)[1]
    day = min(anchor_day, last)
    return date(y, m, day)


def _days360(d1, d2):
    import calendar
    y1, m1, day1 = d1.year, d1.month, d1.day
    y2, m2, day2 = d2.year, d2.month, d2.day
    last1 = calendar.monthrange(y1, m1)[1]
    if day1 == last1:
        day1 = 30
    if day2 == 31 and day1 == 30:
        day2 = 30
    return 360 * (y2 - y1) + 30 * (m2 - m1) + (day2 - day1)


def solve(data):
    principal = int(data["principal"])
    rate = int(data["rate"])
    start = _parse(data["start"])
    first_due = _parse(data["first_due"])
    every = int(data["every"])
    count = int(data["count"])
    holidays = set(_parse(h) for h in data.get("holidays", []))
    extras = [(_parse(e["date"]), int(e["amount"])) for e in data.get("extras", [])]

    anchor = first_due.day

    def working(d):
        return d.weekday() < 5 and d not in holidays

    def payment_date(due):
        d = due
        while not working(d):
            d = d + timedelta(days=1)
        if d.month != due.month or d.year != due.year:
            d = due
            while not working(d):
                d = d - timedelta(days=1)
        return d

    regular = principal // count

    balance = principal
    result = []
    prev_pay_date = None
    prev_due = start
    used_extras = set()

    for n in range(1, count + 1):
        due = _add_months(first_due, (n - 1) * every, anchor)
        pay = payment_date(due)

        # Step 1: extras after previous payment date and before this payment date
        extra_total = 0
        for idx, (ed, amt) in enumerate(extras):
            if idx in used_extras:
                continue
            after_prev = (prev_pay_date is None) or (ed > prev_pay_date)
            if after_prev and ed < pay:
                take = min(amt, balance)
                balance -= take
                extra_total += take
                used_extras.add(idx)

        # Step 2: interest
        days = _days360(prev_due, due)
        interest_exact = Decimal(balance) * Decimal(rate) / Decimal(10000) * Decimal(days) / Decimal(360)
        interest = int(interest_exact.quantize(Decimal(1), rounding=ROUND_HALF_EVEN))

        # Step 3: extras on this payment date
        for idx, (ed, amt) in enumerate(extras):
            if idx in used_extras:
                continue
            if ed == pay:
                take = min(amt, balance)
                balance -= take
                extra_total += take
                used_extras.add(idx)

        # Step 4: principal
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

        prev_pay_date = pay
        prev_due = due

        if balance == 0:
            break

    return result
