from datetime import date, timedelta
from fractions import Fraction
import calendar


def solve(data):
    principal = int(data["principal"])
    rate = int(data["rate"])
    start = date.fromisoformat(data["start"])
    first_due = date.fromisoformat(data["first_due"])
    every = int(data["every"])
    count = int(data["count"])
    holidays = set(date.fromisoformat(h) for h in data.get("holidays", []))
    extras = sorted(
        (date.fromisoformat(e["date"]), int(e["amount"]))
        for e in data.get("extras", [])
    )

    def is_working(d):
        return d.weekday() < 5 and d not in holidays

    def due_date(n):
        idx = first_due.year * 12 + (first_due.month - 1) + (n - 1) * every
        y, m = divmod(idx, 12)
        m += 1
        last = calendar.monthrange(y, m)[1]
        return date(y, m, min(first_due.day, last))

    def payment_date(due):
        if is_working(due):
            return due
        nxt = due + timedelta(days=1)
        while not is_working(nxt):
            nxt += timedelta(days=1)
        if nxt.month != due.month:
            prev = due - timedelta(days=1)
            while not is_working(prev):
                prev -= timedelta(days=1)
            return prev
        return nxt

    def day_count(d1, d2):
        y1, m1, dd1 = d1.year, d1.month, d1.day
        last1 = calendar.monthrange(y1, m1)[1]
        if dd1 == last1:
            dd1 = 30
        y2, m2, dd2 = d2.year, d2.month, d2.day
        if dd2 == 31 and dd1 == 30:
            dd2 = 30
        return 360 * (y2 - y1) + 30 * (m2 - m1) + (dd2 - dd1)

    regular = principal // count
    balance = principal
    result = []
    prev_due = start
    prev_pd = start

    for n in range(1, count + 1):
        due = due_date(n)
        pd = payment_date(due)

        # Step 1: extras strictly after previous payment date and before this payment date
        extra_total = 0
        for d, amt in extras:
            if prev_pd < d < pd and balance > 0:
                use = min(amt, balance)
                balance -= use
                extra_total += use

        # Step 2: interest
        days = day_count(prev_due, due)
        interest = round(Fraction(balance * rate * days, 10000 * 360))

        # Step 3: extras on this payment date
        for d, amt in extras:
            if d == pd and balance > 0:
                use = min(amt, balance)
                balance -= use
                extra_total += use

        # Step 4: principal
        if n == count:
            p = balance
        else:
            p = min(regular, balance)
        balance -= p

        result.append({
            "date": pd.isoformat(),
            "extra": int(extra_total),
            "interest": int(interest),
            "principal": int(p),
            "balance": int(balance),
        })

        if balance == 0:
            break

        prev_due = due
        prev_pd = pd

    return result
