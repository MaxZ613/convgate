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

    def add_months(d, k):
        idx = d.year * 12 + (d.month - 1) + k
        y, m = divmod(idx, 12)
        m += 1
        day = min(first_due.day, calendar.monthrange(y, m)[1])
        return date(y, m, day)

    def working(d):
        return d.weekday() < 5 and d not in holidays

    def pay_date(due):
        if working(due):
            return due
        d = due
        while True:
            d += timedelta(days=1)
            if working(d):
                break
        if d.month != due.month or d.year != due.year:
            d = due
            while True:
                d -= timedelta(days=1)
                if working(d):
                    break
        return d

    def days360(a, b):
        d1 = a.day
        d2 = b.day
        if a.day == calendar.monthrange(a.year, a.month)[1]:
            d1 = 30
        if d2 == 31 and d1 == 30:
            d2 = 30
        return 360 * (b.year - a.year) + 30 * (b.month - a.month) + (d2 - d1)

    def rnd(balance, days):
        num = balance * rate * days
        den = 3600000
        q, r = divmod(num, den)
        if 2 * r > den:
            q += 1
        elif 2 * r == den and q % 2 == 1:
            q += 1
        return q

    regular = principal // count
    balance = principal
    result = []
    prev_due = start
    prev_pay = None
    for n in range(1, count + 1):
        due = add_months(first_due, (n - 1) * every)
        pd = pay_date(due)
        extra_total = 0
        # step 1
        for d, a in sorted(extras, key=lambda x: x[0]):
            if d < pd and (prev_pay is None or d > prev_pay):
                use = min(a, balance)
                balance -= use
                extra_total += use
        interest = rnd(balance, days360(prev_due, due))
        # step 3
        for d, a in extras:
            if d == pd:
                use = min(a, balance)
                balance -= use
                extra_total += use
        if n == count:
            p = balance
        else:
            p = min(regular, balance)
        balance -= p
        result.append({"date": pd.isoformat(), "extra": extra_total,
                       "interest": interest, "principal": p, "balance": balance})
        if balance == 0:
            break
        prev_due = due
        prev_pay = pd
    return result
