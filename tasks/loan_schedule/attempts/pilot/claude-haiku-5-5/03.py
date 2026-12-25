from datetime import date, timedelta
from calendar import monthrange
from fractions import Fraction


def solve(data):
    def parse(s):
        y, m, d = s.split("-")
        return date(int(y), int(m), int(d))

    principal = int(data["principal"])
    rate = int(data["rate"])
    start = parse(data["start"])
    first = parse(data["first_due"])
    every = int(data["every"])
    count = int(data["count"])
    hol = set(parse(h) for h in data.get("holidays", []))
    extras = [(parse(e["date"]), int(e["amount"])) for e in data.get("extras", [])]

    def is_work(d):
        return d.weekday() < 5 and d not in hol

    def due(n):
        k = (n - 1) * every
        idx = first.year * 12 + (first.month - 1) + k
        y = idx // 12
        m = idx % 12 + 1
        dim = monthrange(y, m)[1]
        return date(y, m, min(first.day, dim))

    def paydate(D):
        if is_work(D):
            return D
        nxt = D + timedelta(days=1)
        while not is_work(nxt):
            nxt += timedelta(days=1)
        if nxt.month != D.month:
            x = D - timedelta(days=1)
            while not is_work(x):
                x -= timedelta(days=1)
            return x
        return nxt

    def days_between(p, q):
        y1, m1, d1 = p.year, p.month, p.day
        y2, m2, d2 = q.year, q.month, q.day
        if d1 == monthrange(y1, m1)[1]:
            d1 = 30
        if d2 == 31 and d1 == 30:
            d2 = 30
        return 360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)

    balance = principal
    reg = principal // count
    prev_due = start
    prev_pd = start
    out = []

    for n in range(1, count + 1):
        D = due(n)
        pd = paydate(D)
        extra_total = 0

        # Step 1: extras strictly between previous payment date and this one
        for ed, ea in extras:
            if prev_pd < ed < pd:
                t = min(ea, balance)
                balance -= t
                extra_total += t

        # Step 2: interest on remaining balance for the whole period
        days = days_between(prev_due, D)
        interest = round(Fraction(balance * rate * days, 10000 * 360))

        # Step 3: extras dated on this payment date
        for ed, ea in extras:
            if ed == pd:
                t = min(ea, balance)
                balance -= t
                extra_total += t

        # Step 4: principal part
        if n == count:
            pr = balance
        else:
            pr = min(reg, balance)
        balance -= pr

        out.append({
            "date": pd.isoformat(),
            "extra": int(extra_total),
            "interest": int(interest),
            "principal": int(pr),
            "balance": int(balance),
        })

        prev_due = D
        prev_pd = pd
        if balance == 0:
            break

    return out
