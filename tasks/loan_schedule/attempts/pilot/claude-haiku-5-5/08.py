from datetime import date
from calendar import monthrange


def solve(data):
    def parse(s):
        y, m, d = s.split("-")
        return date(int(y), int(m), int(d))

    P = int(data["principal"])
    rate = int(data["rate"])
    start = parse(data["start"])
    fd = parse(data["first_due"])
    every = int(data["every"])
    count = int(data["count"])
    hol = set(parse(h) for h in data.get("holidays", []))
    extras = [(parse(e["date"]), int(e["amount"])) for e in data.get("extras", [])]

    reg = P // count

    def due(n):
        idx = fd.year * 12 + (fd.month - 1) + (n - 1) * every
        y, m0 = divmod(idx, 12)
        m = m0 + 1
        day = min(fd.day, monthrange(y, m)[1])
        return date(y, m, day)

    def working(d):
        return d.weekday() < 5 and d not in hol

    def pay_date(D):
        if working(D):
            return D
        nd = D
        from datetime import timedelta
        one = timedelta(days=1)
        nd = D + one
        while not working(nd):
            nd += one
        if nd.month != D.month:
            bd = D - one
            while not working(bd):
                bd -= one
            return bd
        return nd

    def days_between(d1, d2):
        d1day = d1.day
        if d1.day == monthrange(d1.year, d1.month)[1]:
            d1day = 30
        d2day = d2.day
        if d2day == 31 and d1day == 30:
            d2day = 30
        return 360 * (d2.year - d1.year) + 30 * (d2.month - d1.month) + (d2day - d1day)

    def round_half_even(num, den):
        q, r = divmod(num, den)
        twice = 2 * r
        if twice > den or (twice == den and q % 2 == 1):
            q += 1
        return q

    result = []
    balance = P
    prev_pay = start
    prev_due = start
    for n in range(1, count + 1):
        D = due(n)
        pd = pay_date(D)
        extra_total = 0
        for ed, ea in extras:
            if prev_pay < ed < pd:
                use = min(ea, balance)
                balance -= use
                extra_total += use
        days = days_between(prev_due, D)
        interest = round_half_even(balance * rate * days, 10000 * 360)
        for ed, ea in extras:
            if ed == pd:
                use = min(ea, balance)
                balance -= use
                extra_total += use
        if n == count:
            princ = balance
        else:
            princ = min(reg, balance)
        balance -= princ
        result.append({
            "date": pd.isoformat(),
            "extra": int(extra_total),
            "interest": int(interest),
            "principal": int(princ),
            "balance": int(balance),
        })
        if balance == 0:
            break
        prev_pay = pd
        prev_due = D
    return result
