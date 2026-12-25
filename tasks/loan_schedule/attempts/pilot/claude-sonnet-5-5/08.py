from datetime import date, timedelta
import calendar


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
        total = first_due.year * 12 + (first_due.month - 1) + (n - 1) * every
        y, m = divmod(total, 12)
        m += 1
        d = min(first_due.day, calendar.monthrange(y, m)[1])
        return date(y, m, d)

    def pay_date(due):
        if working(due):
            return due
        d = due + timedelta(days=1)
        while not working(d):
            d += timedelta(days=1)
        if (d.year, d.month) != (due.year, due.month):
            d = due - timedelta(days=1)
            while not working(d):
                d -= timedelta(days=1)
        return d

    def days360(d1, d2):
        y1, m1, dd1 = d1.year, d1.month, d1.day
        y2, m2, dd2 = d2.year, d2.month, d2.day
        if dd1 == calendar.monthrange(y1, m1)[1]:
            dd1 = 30
        if dd2 == 31 and dd1 == 30:
            dd2 = 30
        return 360 * (y2 - y1) + 30 * (m2 - m1) + (dd2 - dd1)

    def rdiv(num, den):
        q, r = divmod(num, den)
        if 2 * r > den or (2 * r == den and q % 2 == 1):
            q += 1
        return q

    regular = principal // count
    balance = principal
    prev_pay = None
    prev_due = start
    res = []
    for n in range(1, count + 1):
        due = due_date(n)
        pdate = pay_date(due)
        used = 0
        # step 1
        for d, a in extras:
            if d < pdate and (prev_pay is None or d > prev_pay):
                t = min(a, balance)
                balance -= t
                used += t
        # step 2
        days = days360(prev_due, due)
        interest = rdiv(balance * rate * days, 3600000)
        # step 3
        for d, a in extras:
            if d == pdate:
                t = min(a, balance)
                balance -= t
                used += t
        # step 4
        if n == count:
            p = balance
        else:
            p = min(regular, balance)
        balance -= p
        res.append({"date": pdate.isoformat(), "extra": used, "interest": interest,
                    "principal": p, "balance": balance})
        if balance == 0:
            break
        prev_pay = pdate
        prev_due = due
    return res
