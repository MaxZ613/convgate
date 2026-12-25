import datetime
import calendar

def solve(data):
    D = datetime.date

    def parse(s):
        y, m, d = s.split('-')
        return D(int(y), int(m), int(d))

    principal = data["principal"]
    rate = data["rate"]
    start = parse(data["start"])
    fd = parse(data["first_due"])
    every = data["every"]
    count = data["count"]
    hol = set(parse(h) for h in data["holidays"])
    extras = [(parse(e["date"]), e["amount"]) for e in data["extras"]]

    def working(d):
        return d.weekday() < 5 and d not in hol

    def due_date(n):
        tot = fd.year * 12 + (fd.month - 1) + (n - 1) * every
        y, m = divmod(tot, 12)
        m += 1
        last = calendar.monthrange(y, m)[1]
        return D(y, m, min(fd.day, last))

    def pay_date(due):
        if working(due):
            return due
        d = due
        one = datetime.timedelta(days=1)
        while True:
            d += one
            if working(d):
                break
        if d.month != due.month or d.year != due.year:
            d = due
            while True:
                d -= one
                if working(d):
                    break
        return d

    def is_last(d):
        return d.day == calendar.monthrange(d.year, d.month)[1]

    def days360(a, b):
        d1 = a.day
        d2 = b.day
        if is_last(a):
            d1 = 30
        if d2 == 31 and d1 == 30:
            d2 = 30
        return 360 * (b.year - a.year) + 30 * (b.month - a.month) + (d2 - d1)

    reg = principal // count
    balance = principal
    res = []
    prev_due = start
    prev_pay = None
    for n in range(1, count + 1):
        due = due_date(n)
        pd = pay_date(due)
        extra_used = 0
        # step 1
        for (ed, amt) in sorted(extras, key=lambda x: x[0]):
            if ed < pd and (prev_pay is None or ed > prev_pay):
                use = min(amt, balance)
                balance -= use
                extra_used += use
        # step 2
        days = days360(prev_due, due)
        num = balance * rate * days
        den = 3600000
        q, r = divmod(num, den)
        if 2 * r > den or (2 * r == den and q % 2 == 1):
            q += 1
        interest = q
        # step 3
        for (ed, amt) in extras:
            if ed == pd:
                use = min(amt, balance)
                balance -= use
                extra_used += use
        # step 4
        if n == count:
            p = balance
        else:
            p = min(reg, balance)
        balance -= p
        res.append({"date": pd.isoformat(), "extra": extra_used,
                    "interest": interest, "principal": p, "balance": balance})
        if balance == 0:
            break
        prev_due = due
        prev_pay = pd
    return res
