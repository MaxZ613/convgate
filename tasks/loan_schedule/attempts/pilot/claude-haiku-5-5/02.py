from datetime import date, timedelta
from calendar import monthrange
from fractions import Fraction


def solve(data):
    principal = int(data["principal"])
    rate = int(data["rate"])
    start = date.fromisoformat(data["start"])
    first = date.fromisoformat(data["first_due"])
    every = int(data["every"])
    count = int(data["count"])
    holidays = {date.fromisoformat(h) for h in data.get("holidays", [])}
    extras = sorted(
        (date.fromisoformat(e["date"]), int(e["amount"])) for e in data.get("extras", [])
    )

    def add_months(k):
        idx = first.year * 12 + (first.month - 1) + k
        y = idx // 12
        m = idx % 12 + 1
        day = min(first.day, monthrange(y, m)[1])
        return date(y, m, day)

    def working(d):
        return d.weekday() < 5 and d not in holidays

    def pay_date(D):
        if working(D):
            return D
        N = D + timedelta(days=1)
        while not working(N):
            N += timedelta(days=1)
        if N.month != D.month:
            B = D - timedelta(days=1)
            while not working(B):
                B -= timedelta(days=1)
            return B
        return N

    def interest_days(d1, d2):
        y1, m1, dd1 = d1.year, d1.month, d1.day
        y2, m2, dd2 = d2.year, d2.month, d2.day
        if dd1 == monthrange(y1, m1)[1]:
            dd1 = 30
        if dd2 == 31 and dd1 == 30:
            dd2 = 30
        return 360 * (y2 - y1) + 30 * (m2 - m1) + (dd2 - dd1)

    regular = principal // count
    balance = principal
    result = []
    idx = 0
    n_ext = len(extras)

    for n in range(1, count + 1):
        due = add_months((n - 1) * every)
        pay = pay_date(due)
        prev_due = start if n == 1 else add_months((n - 2) * every)

        extra_total = 0
        # Step 1: extras dated before this payment date
        while idx < n_ext and extras[idx][0] < pay:
            used = min(extras[idx][1], balance)
            balance -= used
            extra_total += used
            idx += 1

        # Interest on remaining balance
        days = interest_days(prev_due, due)
        interest = round(Fraction(balance * rate * days, 10000 * 360))

        # Step 3: extras dated on this payment date
        while idx < n_ext and extras[idx][0] == pay:
            used = min(extras[idx][1], balance)
            balance -= used
            extra_total += used
            idx += 1

        # Step 4: principal part
        if balance == 0:
            p = 0
        elif n == count:
            p = balance
        else:
            p = min(regular, balance)
        balance -= p

        result.append({
            "date": pay.isoformat(),
            "extra": int(extra_total),
            "interest": int(interest),
            "principal": int(p),
            "balance": int(balance),
        })

        if balance == 0:
            break

    return result
