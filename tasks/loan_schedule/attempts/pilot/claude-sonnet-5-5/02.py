import calendar
from datetime import date, timedelta


def solve(data):
    def pd(s):
        y, m, d = s.split("-")
        return date(int(y), int(m), int(d))

    principal = data["principal"]
    rate = data["rate"]
    start = pd(data["start"])
    first = pd(data["first_due"])
    every = data["every"]
    count = data["count"]
    hol = set(pd(h) for h in data["holidays"])
    extras = [(pd(e["date"]), e["amount"]) for e in data["extras"]]

    def working(d):
        return d.weekday() < 5 and d not in hol

    def due_date(n):
        total = first.year * 12 + (first.month - 1) + (n - 1) * every
        y, m = divmod(total, 12)
        m += 1
        day = min(first.day, calendar.monthrange(y, m)[1])
        return date(y, m, day)

    def pay_date(d):
        if working(d):
            return d
        n = d
        while not working(n):
            n += timedelta(days=1)
        if n.month != d.month or n.year != d.year:
            p = d
            while not working(p):
                p -= timedelta(days=1)
            return p
        return n

    def is_last(d):
        return (d + timedelta(days=1)).month != d.month

    def days360(a, b):
        d1 = a.day
        d2 = b.day
        if is_last(a):
            d1 = 30
        if d2 == 31 and d1 == 30:
            d2 = 30
        return 360 * (b.year - a.year) + 30 * (b.month - a.month) + (d2 - d1)

    def interest(bal, days):
        num = bal * rate * days
        den = 3600000
        q, r = divmod(num, den)
        if 2 * r > den or (2 * r == den and q % 2 == 1):
            q += 1
        return q

    regular = principal // count
    bal = principal
    res = []
    prev_due = start
    prev_pay = None
    for n in range(1, count + 1):
        due = due_date(n)
        pdte = pay_date(due)
        extra = 0
        # step 1
        for d, a in sorted(extras, key=lambda x: x[0]):
            if d < pdte and (prev_pay is None or d > prev_pay):
                use = min(a, bal)
                bal -= use
                extra += use
        days = days360(prev_due, due)
        intr = interest(bal, days)
        # step 3
        for d, a in extras:
            if d == pdte:
                use = min(a, bal)
                bal -= use
                extra += use
        if n == count:
            pr = bal
        else:
            pr = min(regular, bal)
        bal -= pr
        res.append({"date": pdte.isoformat(), "extra": extra, "interest": intr,
                    "principal": pr, "balance": bal})
        if bal == 0:
            break
        prev_due = due
        prev_pay = pdte
    return res
