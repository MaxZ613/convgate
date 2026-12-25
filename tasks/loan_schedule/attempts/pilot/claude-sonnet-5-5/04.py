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
        total = first_due.month - 1 + (n - 1) * every
        y = first_due.year + total // 12
        m = total % 12 + 1
        d = min(first_due.day, calendar.monthrange(y, m)[1])
        return date(y, m, d)

    def pay_date(due):
        if working(due):
            return due
        d = due
        while True:
            d += timedelta(days=1)
            if working(d):
                break
        if (d.year, d.month) != (due.year, due.month):
            d = due
            while True:
                d -= timedelta(days=1)
                if working(d):
                    break
        return d

    def days360(d1, d2):
        y1, m1, dd1 = d1.year, d1.month, d1.day
        y2, m2, dd2 = d2.year, d2.month, d2.day
        if dd1 == calendar.monthrange(y1, m1)[1]:
            dd1 = 30
        if dd2 == 31 and dd1 == 30:
            dd2 = 30
        return 360 * (y2 - y1) + 30 * (m2 - m1) + (dd2 - dd1)

    def interest(balance, days):
        num = balance * rate * days
        den = 3600000
        q, r = divmod(num, den)
        if 2 * r > den or (2 * r == den and q % 2 == 1):
            q += 1
        return q

    regular = principal // count
    balance = principal
    prev_pay = None
    prev_due = start
    result = []
    for n in range(1, count + 1):
        due = due_date(n)
        pd = pay_date(due)
        used = 0
        # step 1
        s1 = sum(a for d, a in extras if (prev_pay is None or d > prev_pay) and d < pd)
        t = min(s1, balance)
        balance -= t
        used += t
        # step 2
        intr = interest(balance, days360(prev_due, due))
        # step 3
        s3 = sum(a for d, a in extras if d == pd)
        t = min(s3, balance)
        balance -= t
        used += t
        # step 4
        if n == count:
            pr = balance
        else:
            pr = min(regular, balance)
        balance -= pr
        result.append({"date": pd.isoformat(), "extra": used, "interest": intr,
                       "principal": pr, "balance": balance})
        if balance == 0:
            break
        prev_pay = pd
        prev_due = due
    return result
