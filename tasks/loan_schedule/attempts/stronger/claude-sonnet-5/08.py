from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_EVEN

def solve(data):
    principal = data["principal"]
    rate = data["rate"]
    start = date.fromisoformat(data["start"])
    first_due = date.fromisoformat(data["first_due"])
    every = data["every"]
    count = data["count"]
    holidays = set(date.fromisoformat(h) for h in data["holidays"])
    extras_in = data["extras"]

    def add_months(d, months):
        y = d.year + (d.month - 1 + months) // 12
        m = (d.month - 1 + months) % 12 + 1
        return y, m

    def last_day_of_month(y, m):
        if m == 12:
            ny, nm = y+1, 1
        else:
            ny, nm = y, m+1
        return (date(ny, nm, 1) - timedelta(days=1)).day

    day = first_due.day
    due_dates = []
    for n in range(1, count+1):
        y, m = add_months(first_due, (n-1)*every)
        ld = last_day_of_month(y, m)
        dd = min(day, ld)
        due_dates.append(date(y, m, dd))

    def is_working(d):
        return d.weekday() < 5 and d not in holidays

    def payment_date(due):
        if is_working(due):
            return due
        d = due
        while True:
            d = d + timedelta(days=1)
            if is_working(d):
                if d.month != due.month or d.year != due.year:
                    # go back from due to find last working day before due
                    d2 = due
                    while True:
                        d2 = d2 - timedelta(days=1)
                        if is_working(d2):
                            return d2
                else:
                    return d

    pay_dates = [payment_date(dd) for dd in due_dates]

    def interest_days(d1, d2):
        y1, m1, dd1 = d1.year, d1.month, d1.day
        y2, m2, dd2 = d2.year, d2.month, d2.day
        # check if d1 is last day of its month
        if m1 == 12:
            ny, nm = y1+1, 1
        else:
            ny, nm = y1, m1+1
        ld1 = (date(ny, nm, 1) - timedelta(days=1)).day
        if dd1 == ld1:
            dd1 = 30
        if dd2 == 31 and dd1 == 30:
            dd2 = 30
        return 360*(y2-y1) + 30*(m2-m1) + (dd2-dd1)

    regular_principal = (principal * 100 // (count * 100)) if False else None
    # regular principal part = principal / count rounded down to whole cent
    # principal is in whole cents (integer), so division:
    regular_principal = principal // count

    # extras: list of (date, amount) - need mutable amounts
    extras = [{"date": date.fromisoformat(e["date"]), "amount": e["amount"]} for e in extras_in]
    extras.sort(key=lambda e: e["date"])

    balance = principal
    prev_payment_date = None
    prev_due = start
    results = []

    extra_idx = 0
    n_extras = len(extras)

    for n in range(count):
        due = due_dates[n]
        pdate = pay_dates[n]

        # Step 1: extras dated after prev_payment_date and before this payment date
        # for first payment: all extras dated before its payment date
        extra_used_1 = 0
        for e in extras:
            if e["amount"] <= 0:
                continue
            edate = e["date"]
            if prev_payment_date is None:
                cond = edate < pdate
            else:
                cond = (edate > prev_payment_date) and (edate < pdate)
            if cond:
                amt = min(e["amount"], balance)
                balance -= amt
                e["amount"] -= amt
                extra_used_1 += amt

        # Step 2: interest
        if n == 0:
            period_start = start
        else:
            period_start = due_dates[n-1]
        days = interest_days(period_start, due)
        rate_dec = Decimal(rate) / Decimal(10000)
        bal_dec = Decimal(balance)
        days_dec = Decimal(days)
        interest_exact = bal_dec * rate_dec * days_dec / Decimal(360)
        interest = int(interest_exact.quantize(Decimal("1"), rounding=ROUND_HALF_EVEN))

        # Step 3: extras dated on this payment date
        extra_used_2 = 0
        for e in extras:
            if e["amount"] <= 0:
                continue
            edate = e["date"]
            if edate == pdate:
                amt = min(e["amount"], balance)
                balance -= amt
                e["amount"] -= amt
                extra_used_2 += amt

        extra_total = extra_used_1 + extra_used_2

        # Step 4: principal part
        if n == count - 1:
            princ = balance
        else:
            princ = min(regular_principal, balance)
        balance -= princ

        results.append({
            "date": pdate.isoformat(),
            "extra": extra_total,
            "interest": interest,
            "principal": princ,
            "balance": balance
        })

        prev_payment_date = pdate

        if balance == 0:
            break

    return results
