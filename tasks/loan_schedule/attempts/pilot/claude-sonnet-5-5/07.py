import calendar
from datetime import date, timedelta


def solve(data):
    principal = data["principal"]
    rate = data["rate"]
    start = date.fromisoformat(data["start"])
    first_due = date.fromisoformat(data["first_due"])
    every = data["every"]
    count = data["count"]
    holidays = set(date.fromisoformat(h) for h in data["holidays"])
    extras = [(date.fromisoformat(e["date"]), e["amount"]) for e in data["extras"]]

    def working(d):
        return d.weekday() < 5 and d not in holidays

    def due_date(n):
        idx = first_due.year * 12 + (first_due.month - 1) + (n - 1) * every
        y, m = divmod(idx, 12)
        m += 1
        d = min(first_due.day, calendar.monthrange(y, m)[1])
        return date(y, m, d)

    def pay_date(due):
        if working(due):
            return due
        nd = due
        while not working(nd):
            nd += timedelta(days=1)
        if nd.month != due.month or nd.year != due.year:
            pd = due
            while not working(pd):
                pd -= timedelta(days=1)
            return pd
        return nd

    def days360(d1, d2):
        y1, m1, dd1 = d1.year, d1.month, d1.day
        y2, m2, dd2 = d2.year, d2.month, d2.day
        if dd1 == calendar.monthrange(y1, m1)[1]:
            dd1 = 30
        if dd2 == 31 and dd1 == 30:
            dd2 = 30
        return 360 * (y2 - y1) + 30 * (m2 - m1) + (dd2 - dd1)

    regular = principal // count
    balance = principal
    result = []
    prev_pd = None
    prev_due = start
    for n in range(1, count + 1):
        due = due_date(n)
        pd = pay_date(due)
        extra_total = 0
        # step 1
        for d, a in sorted(extras, key=lambda x: x[0]):
            if d < pd and (prev_pd is None or d > prev_pd):
                use = min(a, balance)
                balance -= use
                extra_total += use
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
            if d == pd:
                use = min(a, balance)
                balance -= use
                extra_total += use
        # step 4
        if n == count:
            p = balance
        else:
            p = min(regular, balance)
        balance -= p
        result.append({
            "date": pd.isoformat(),
            "extra": extra_total,
            "interest": interest,
            "principal": p,
            "balance": balance,
        })
        if balance == 0:
            break
        prev_pd = pd
        prev_due = due
    return result
