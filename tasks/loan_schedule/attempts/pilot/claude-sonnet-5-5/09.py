import calendar
from datetime import date, timedelta


def solve(data):
    def pd(s):
        y, m, d = s.split("-")
        return date(int(y), int(m), int(d))

    principal = data["principal"]
    rate = data["rate"]
    start = pd(data["start"])
    first_due = pd(data["first_due"])
    every = data["every"]
    count = data["count"]
    holidays = {pd(h) for h in data["holidays"]}
    extras = [(pd(e["date"]), e["amount"]) for e in data["extras"]]

    def add_months(d0, k):
        t = d0.month - 1 + k
        y = d0.year + t // 12
        m = t % 12 + 1
        dd = min(d0.day, calendar.monthrange(y, m)[1])
        return date(y, m, dd)

    def working(d):
        return d.weekday() < 5 and d not in holidays

    def pay_date(due):
        if working(due):
            return due
        n = due + timedelta(days=1)
        while not working(n):
            n += timedelta(days=1)
        if n.month != due.month or n.year != due.year:
            p = due - timedelta(days=1)
            while not working(p):
                p -= timedelta(days=1)
            return p
        return n

    def days360(d1, d2):
        a = d1.day
        b = d2.day
        if d1.day == calendar.monthrange(d1.year, d1.month)[1]:
            a = 30
        if b == 31 and a == 30:
            b = 30
        return 360 * (d2.year - d1.year) + 30 * (d2.month - d1.month) + (b - a)

    regular = principal // count
    balance = principal
    res = []
    prev_due = start
    prev_pay = None
    for n in range(1, count + 1):
        due = add_months(first_due, (n - 1) * every)
        pay = pay_date(due)
        extra_used = 0
        # step 1
        for d, a in sorted(extras, key=lambda x: x[0]):
            if d < pay and (prev_pay is None or d > prev_pay):
                use = min(a, balance)
                balance -= use
                extra_used += use
        # step 2
        days = days360(prev_due, due)
        num = balance * rate * days
        den = 10000 * 360
        q, r = divmod(num, den)
        if 2 * r > den or (2 * r == den and q % 2 == 1):
            q += 1
        interest = q
        # step 3
        for d, a in extras:
            if d == pay:
                use = min(a, balance)
                balance -= use
                extra_used += use
        # step 4
        if n == count:
            p = balance
        else:
            p = min(regular, balance)
        balance -= p
        res.append({"date": pay.isoformat(), "extra": extra_used,
                    "interest": interest, "principal": p, "balance": balance})
        if balance == 0:
            break
        prev_due = due
        prev_pay = pay
    return res
