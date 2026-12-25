from datetime import date, timedelta
from fractions import Fraction
import calendar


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
    extras = [(parse(e["date"]), int(e["amount"])) for e in data.get("extras", [])]

    def is_work(d):
        return d.weekday() < 5 and d not in hol

    def due(n):
        m0 = first.month - 1 + (n - 1) * every
        y = first.year + m0 // 12
        m = m0 % 12 + 1
        day = min(first.day, calendar.monthrange(y, m)[1])
        return date(y, m, day)

    def paydate(D):
        if is_work(D):
            return D
        d = D + timedelta(days=1)
        while not is_work(d):
            d += timedelta(days=1)
        if d.month != D.month:
            d = D - timedelta(days=1)
            while not is_work(d):
                d -= timedelta(days=1)
        return d

    def days_between(a, b):
        y1, m1, d1 = a.year, a.month, a.day
        y2, m2, d2 = b.year, b.month, b.day
        if a.day == calendar.monthrange(a.year, a.month)[1]:
            d1 = 30
        if d2 == 31 and d1 == 30:
            d2 = 30
        return 360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)

    balance = P
    reg = P // count
    prev_pay = date.min
    prev_due = start
    out = []
    for n in range(1, count + 1):
        D = due(n)
        pd = paydate(D)
        extra_total = 0
        # step 1
        for ed, amt in extras:
            if prev_pay < ed < pd:
                u = min(amt, balance)
                balance -= u
                extra_total += u
        # step 2
        days = days_between(prev_due, D)
        interest = int(round(Fraction(balance * rate * days, 3600000)))
        # step 3
        for ed, amt in extras:
            if ed == pd:
                u = min(amt, balance)
                balance -= u
                extra_total += u
        # step 4
        if n == count:
            principal = balance
        else:
            principal = min(reg, balance)
        balance -= principal
        out.append({
            "date": pd.isoformat(),
            "extra": int(extra_total),
            "interest": int(interest),
            "principal": int(principal),
            "balance": int(balance),
        })
        if balance == 0:
            break
        prev_pay = pd
        prev_due = D
    return out
