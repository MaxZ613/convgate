import datetime as dt
import calendar


def solve(data):
    def pd(s):
        y, m, d = s.split("-")
        return dt.date(int(y), int(m), int(d))

    principal = int(data["principal"])
    rate = int(data["rate"])
    start = pd(data["start"])
    first_due = pd(data["first_due"])
    every = int(data["every"])
    count = int(data["count"])
    hol = set(pd(h) for h in data.get("holidays", []))
    extras = sorted((pd(e["date"]), int(e["amount"])) for e in data.get("extras", []))

    def working(d):
        return d.weekday() < 5 and d not in hol

    def due(n):
        m = first_due.month - 1 + (n - 1) * every
        y = first_due.year + m // 12
        mo = m % 12 + 1
        last = calendar.monthrange(y, mo)[1]
        return dt.date(y, mo, min(first_due.day, last))

    def paydate(D):
        if working(D):
            return D
        N = D + dt.timedelta(days=1)
        while not working(N):
            N += dt.timedelta(days=1)
        if N.month == D.month:
            return N
        B = D - dt.timedelta(days=1)
        while not working(B):
            B -= dt.timedelta(days=1)
        return B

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
    bal = principal
    prev_due = start
    prev_pay = start
    out = []
    for n in range(1, count + 1):
        D = due(n)
        P = paydate(D)
        used1 = 0
        for ed, ea in extras:
            if prev_pay < ed < P and bal > 0:
                u = min(ea, bal)
                bal -= u
                used1 += u
        days = days_between(prev_due, D)
        intr = interest_of(bal, days)
        used3 = 0
        for ed, ea in extras:
            if ed == P and bal > 0:
                u = min(ea, bal)
                bal -= u
                used3 += u
        if n == count:
            pay = bal
        else:
            pay = min(reg, bal)
        bal -= pay
        out.append({
            "date": P.isoformat(),
            "extra": int(used1 + used3),
            "interest": int(intr),
            "principal": int(pay),
            "balance": int(bal),
        })
        prev_due = D
        prev_pay = P
        if bal == 0:
            break
    return out
