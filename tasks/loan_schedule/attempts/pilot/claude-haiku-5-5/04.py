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
    extras = [(date.fromisoformat(e["date"]), int(e["amount"]))
              for e in data.get("extras", [])]

    def is_work(d):
        return d.weekday() < 5 and d not in holidays

    def pay_date(due):
        if is_work(due):
            return due
        nd = due + timedelta(days=1)
        while not is_work(nd):
            nd += timedelta(days=1)
        if nd.month == due.month and nd.year == due.year:
            return nd
        bd = due - timedelta(days=1)
        while not is_work(bd):
            bd -= timedelta(days=1)
        return bd

    def due_date(n):
        k = (n - 1) * every
        total = first.year * 12 + (first.month - 1) + k
        y = total // 12
        m = total % 12 + 1
        last = monthrange(y, m)[1]
        return date(y, m, min(first.day, last))

    def interest_days(p, d):
        d1 = p.day
        if p.day == monthrange(p.year, p.month)[1]:
            d1 = 30
        d2 = d.day
        if d2 == 31 and d1 == 30:
            d2 = 30
        return 360 * (d.year - p.year) + 30 * (d.month - p.month) + (d2 - d1)

    bal = principal
    reg = principal // count
    prev_pay = start
    prev_due = start
    out = []

    for n in range(1, count + 1):
        due = due_date(n)
        pd = pay_date(due)

        extra_total = 0
        # Step 1: extras strictly after previous payment date, strictly before this one.
        for e_date, amt in extras:
            if prev_pay < e_date < pd:
                use = min(amt, bal)
                bal -= use
                extra_total += use

        # Step 2: interest on remaining balance for the whole period.
        days = interest_days(prev_due, due)
        interest = round(Fraction(bal * rate * days, 10000 * 360))

        # Step 3: extras dated on this payment date.
        for e_date, amt in extras:
            if e_date == pd:
                use = min(amt, bal)
                bal -= use
                extra_total += use

        # Step 4: principal part.
        if n == count:
            princ = bal
        else:
            princ = min(reg, bal)
        bal -= princ

        out.append({
            "date": pd.isoformat(),
            "extra": int(extra_total),
            "interest": int(interest),
            "principal": int(princ),
            "balance": int(bal),
        })

        prev_pay = pd
        prev_due = due
        if bal == 0:
            break

    return out
