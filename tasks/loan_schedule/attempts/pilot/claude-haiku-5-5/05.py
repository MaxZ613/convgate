import calendar
import datetime as dt


def solve(data):
    principal = int(data["principal"])
    rate = int(data["rate"])
    start = dt.date.fromisoformat(data["start"])
    first_due = dt.date.fromisoformat(data["first_due"])
    every = int(data["every"])
    count = int(data["count"])
    hol = set(dt.date.fromisoformat(h) for h in data.get("holidays", []))
    extras = []
    for e in data.get("extras", []):
        extras.append((dt.date.fromisoformat(e["date"]), int(e["amount"])))
    extras.sort()

    def due(n):
        mo = first_due.month - 1 + (n - 1) * every
        y = first_due.year + mo // 12
        m = mo % 12 + 1
        last = calendar.monthrange(y, m)[1]
        return dt.date(y, m, min(first_due.day, last))

    def working(d):
        return d.weekday() < 5 and d not in hol

    def pay_date(d):
        if working(d):
            return d
        n = d + dt.timedelta(days=1)
        while not working(n):
            n += dt.timedelta(days=1)
        if n.month != d.month:
            p = d - dt.timedelta(days=1)
            while not working(p):
                p -= dt.timedelta(days=1)
            return p
        return n

    def days_between(d1, d2):
        last1 = calendar.monthrange(d1.year, d1.month)[1]
        y1, m1, dd1 = d1.year, d1.month, d1.day
        if d1.day == last1:
            dd1 = 30
        y2, m2, dd2 = d2.year, d2.month, d2.day
        if dd2 == 31 and dd1 == 30:
            dd2 = 30
        return 360 * (y2 - y1) + 30 * (m2 - m1) + (dd2 - dd1)

    def interest_of(bal, days):
        num = bal * rate * days
        den = 3600000
        q, r = divmod(num, den)
        if 2 * r > den or (2 * r == den and q % 2 == 1):
            q += 1
        return q

    reg = principal // count
    balance = principal
    prev_pay = None
    prev_due = start
    result = []

    for i in range(1, count + 1):
        dd = due(i)
        pd = pay_date(dd)
        extra_sum = 0

        def apply(amount):
            nonlocal balance, extra_sum
            used = min(amount, balance)
            balance -= used
            extra_sum += used

        # Step 1: extras strictly between previous payment date and this one
        for ed, ea in extras:
            if (prev_pay is None or ed > prev_pay) and ed < pd:
                apply(ea)

        # Step 2: interest
        days = days_between(prev_due, dd)
        interest = interest_of(balance, days)

        # Step 3: extras on this payment date
        for ed, ea in extras:
            if ed == pd:
                apply(ea)

        # Step 4: principal
        if i == count:
            p = balance
        else:
            p = min(balance, reg)
        balance -= p

        result.append({
            "date": pd.isoformat(),
            "extra": int(extra_sum),
            "interest": int(interest),
            "principal": int(p),
            "balance": int(balance),
        })

        prev_pay = pd
        prev_due = dd
        if balance == 0:
            break

    return result
