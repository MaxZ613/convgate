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

    def interest_calc(balance, days):
        num = balance * rate * days
        den = 3600000
        q, r = divmod(num, den)
        if 2 * r > den or (2 * r == den and q % 2 == 1):
            q += 1
        return q

    regular = principal // count
    balance = principal
    result = []
    prev_pay = None
    prev_due = start
    for n in range(1, count + 1):
        due = due_date(n)
        pdte = pay_date(due)
        extra_total = 0
        # step 1
        for d, a in sorted(extras, key=lambda x: x[0]):
            if d < pdte and (prev_pay is None or d > prev_pay):
                use = min(a, balance)
                balance -= use
                extra_total += use
        # step 2
        interest = interest_calc(balance, days360(prev_due, due))
        # step 3
        for d, a in extras:
            if d == pdte:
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
            "date": pdte.isoformat(),
            "extra": extra_total,
            "interest": interest,
            "principal": p,
            "balance": balance,
        })
        if balance == 0:
            break
        prev_pay = pdte
        prev_due = due
    return result
