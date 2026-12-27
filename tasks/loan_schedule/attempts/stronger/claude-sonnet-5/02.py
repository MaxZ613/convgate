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
        total = d.year * 12 + (d.month - 1) + months
        y = total // 12
        m = total % 12 + 1
        return y, m

    def last_day_of_month(y, m):
        if m == 12:
            ny, nm = y + 1, 1
        else:
            ny, nm = y, m + 1
        return (date(ny, nm, 1) - timedelta(days=1)).day

    def due_date(n):
        # n is 1-indexed payment number
        months = (n - 1) * every
        y, m = add_months(first_due, months)
        day = first_due.day
        ld = last_day_of_month(y, m)
        if day > ld:
            day = ld
        return date(y, m, day)

    def is_working_day(d):
        if d.weekday() >= 5:
            return False
        if d in holidays:
            return False
        return True

    def payment_date(due):
        if is_working_day(due):
            return due
        # next working day after due
        d = due + timedelta(days=1)
        while not is_working_day(d):
            d += timedelta(days=1)
        if d.month != due.month or d.year != due.year:
            # go to last working day before due
            d = due - timedelta(days=1)
            while not is_working_day(d):
                d -= timedelta(days=1)
            return d
        return d

    def interest_days(d1, d2):
        y1, m1, day1 = d1.year, d1.month, d1.day
        y2, m2, day2 = d2.year, d2.month, d2.day

        # check if d1 is last day of its month
        ld1 = last_day_of_month(y1, m1)
        if day1 == ld1:
            day1 = 30

        if day2 == 31 and day1 == 30:
            day2 = 30

        return 360 * (y2 - y1) + 30 * (m2 - m1) + (day2 - day1)

    # regular principal part
    regular_principal = (principal * 100 // count) // 100  # principal/count rounded down to whole cent
    # principal is in whole cents (integer), count is integer
    # principal / count rounded down to whole cent -> since principal is integer cents, this is just floor division
    regular_principal = principal // count

    # compute due dates and payment dates for all payments
    due_dates = [due_date(n) for n in range(1, count + 1)]
    pay_dates = [payment_date(d) for d in due_dates]

    # extras: list of (date, amount), mutable amounts
    extras = []
    for e in extras_in:
        extras.append([date.fromisoformat(e["date"]), e["amount"]])

    balance = principal
    rate_dec = Decimal(rate)
    results = []

    prev_due = start
    prev_pay_date = None  # for first payment, previous payment date doesn't exist

    for n in range(1, count + 1):
        due = due_dates[n - 1]
        pay = pay_dates[n - 1]

        # Step 1: extras dated after previous payment date and before this payment date
        # For first payment: extras dated before its payment date
        extra_used_1 = 0
        if n == 1:
            for ex in extras:
                if ex[1] > 0 and ex[0] < pay:
                    used = min(ex[1], balance)
                    balance -= used
                    ex[1] -= used
                    extra_used_1 += used
        else:
            for ex in extras:
                if ex[1] > 0 and ex[0] > prev_pay_date and ex[0] < pay:
                    used = min(ex[1], balance)
                    balance -= used
                    ex[1] -= used
                    extra_used_1 += used

        # Step 2: interest on remaining balance for whole period (prev_due to due)
        days = interest_days(prev_due, due)
        # interest = balance * rate / 10000 * days / 360
        bal_dec = Decimal(balance)
        days_dec = Decimal(days)
        interest_exact = bal_dec * rate_dec / Decimal(10000) * days_dec / Decimal(360)
        interest = int(interest_exact.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN))

        # Step 3: extras dated exactly on this payment date
        extra_used_2 = 0
        for ex in extras:
            if ex[1] > 0 and ex[0] == pay:
                used = min(ex[1], balance)
                balance -= used
                ex[1] -= used
                extra_used_2 += used

        total_extra = extra_used_1 + extra_used_2

        # Step 4: principal part
        if n == count:
            princ = balance
        else:
            princ = min(regular_principal, balance)
        balance -= princ

        results.append({
            "date": pay.isoformat(),
            "extra": total_extra,
            "interest": interest,
            "principal": princ,
            "balance": balance
        })

        prev_due = due
        prev_pay_date = pay

        if balance == 0:
            break

    return results
