from datetime import date, timedelta
import calendar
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

    def due(n):
        total = first.month - 1 + (n - 1) * every
        y = first.year + total // 12
        m = total % 12 + 1
        last = calendar.monthrange(y, m)[1]
        return date(y, m, min(first.day, last))

    def working(d):
        return d.weekday() < 5 and d not in hol

    def pay_date(d):
        if working(d):
            return d
        nd = d + timedelta(days=1)
        while not working(nd):
            nd += timedelta(days=1)
        if (nd.year, nd.month) != (d.year, d.month):
            pd = d - timedelta(days=1)
            while not working(pd):
                pd -= timedelta(days=1)
            return pd
        return nd

    def days_between(d1, d2):
        y1, m1, dd1 = d1.year, d1.month, d1.day
        y2, m2, dd2 = d2.year, d2.month, d2.day
        if dd1 == calendar.monthrange(y1, m1)[1]:
            dd1 = 30
        if dd2 == 31 and dd1 == 30:
            dd2 = 30
        return 360 * (y2 - y1) + 30 * (m2 - m1) + (dd2 - dd1)

    balance = principal
    regular = principal // count
    prev_due = start
    prev_pd = None
    out = []

    for k in range(1, count + 1):
        d = due(k)
        pd = pay_date(d)

        extra_sum = 0
        for ed, ea in extras:
            if (prev_pd is None or ed > prev_pd) and ed < pd:
                use = min(ea, balance)
                balance -= use
                extra_sum += use

        days = days_between(prev_due, d)
        interest = int(round(Fraction(balance * rate * days, 3600000)))

        for ed, ea in extras:
            if ed == pd:
                use = min(ea, balance)
                balance -= use
                extra_sum += use

        if k == count:
            princ = balance
        else:
            princ = min(regular, balance)
        balance -= princ

        out.append({
            "date": pd.isoformat(),
            "extra": int(extra_sum),
            "interest": int(interest),
            "principal": int(princ),
            "balance": int(balance),
        })

        if balance == 0:
            break
        prev_due = d
        prev_pd = pd

    return out
