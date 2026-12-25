from datetime import date, timedelta
import calendar
from fractions import Fraction


def solve(data):
    def parse(s):
        y, m, d = s.split("-")
        return date(int(y), int(m), int(d))

    P = int(data["principal"])
    rate = int(data["rate"])
    start = parse(data["start"])
    first = parse(data["first_due"])
    every = int(data["every"])
    count = int(data["count"])
    hol = set(parse(h) for h in data.get("holidays", []))
    extras = sorted(
        (parse(e["date"]), int(e["amount"])) for e in data.get("extras", [])
    )

    def due(n):
        idx = first.month - 1 + (n - 1) * every
        y = first.year + idx // 12
        m = idx % 12 + 1
        dim = calendar.monthrange(y, m)[1]
        return date(y, m, min(first.day, dim))

    def working(d):
        return d.weekday() < 5 and d not in hol

    def paydate(D):
        if working(D):
            return D
        N = D + timedelta(days=1)
        while not working(N):
            N += timedelta(days=1)
        if N.month != D.month:
            X = D - timedelta(days=1)
            while not working(X):
                X -= timedelta(days=1)
            return X
        return N

    def days360(a, b):
        y1, m1, d1 = a.year, a.month, a.day
        y2, m2, d2 = b.year, b.month, b.day
        if d1 == calendar.monthrange(y1, m1)[1]:
            d1 = 30
        if d2 == 31 and d1 == 30:
            d2 = 30
        return 360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)

    bal = P
    reg = P // count
    prev_pay = None
    prev_due = start
    res = []
    for n in range(1, count + 1):
        D = due(n)
        pd = paydate(D)
        extra = 0
        # step 1
        for ed, ea in extras:
            if (prev_pay is None or ed > prev_pay) and ed < pd:
                use = min(ea, bal)
                bal -= use
                extra += use
        # step 2
        days = days360(prev_due, D)
        interest = round(Fraction(bal * rate * days, 10000 * 360))
        # step 3
        for ed, ea in extras:
            if ed == pd:
                use = min(ea, bal)
                bal -= use
                extra += use
        # step 4
        if n == count:
            principal = bal
        else:
            principal = min(reg, bal)
        bal -= principal
        res.append({
            "date": pd.isoformat(),
            "extra": int(extra),
            "interest": int(interest),
            "principal": int(principal),
            "balance": int(bal),
        })
        prev_pay = pd
        prev_due = D
        if bal == 0:
            break
    return res
