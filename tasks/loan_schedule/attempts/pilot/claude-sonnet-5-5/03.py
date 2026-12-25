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
    first_due = parse(data["first_due"])
    every = data["every"]
    count = data["count"]
    holidays = set(parse(h) for h in data["holidays"])
    extras = [(parse(e["date"]), e["amount"]) for e in data["extras"]]

    def working(d):
        return d.weekday() < 5 and d not in holidays

    def due_date(n):
        total = first_due.year * 12 + (first_due.month - 1) + (n - 1) * every
        y, m = divmod(total, 12)
        m += 1
        day = min(first_due.day, calendar.monthrange(y, m)[1])
        return D(y, m, day)

    def pay_date(due):
        if working(due):
            return due
        d = due
        one = datetime.timedelta(days=1)
        while True:
            d += one
            if working(d):
                break
        if d.month == due.month and d.year == due.year:
            return d
        d = due
        while True:
            d -= one
            if working(d):
                return d

    def last_day(d):
        return d.day == calendar.monthrange(d.year, d.month)[1]

    def days360(d1, d2):
        a1 = d1.day
        a2 = d2.day
        if last_day(d1):
            a1 = 30
        if a2 == 31 and a1 == 30:
            a2 = 30
        return 360 * (d2.year - d1.year) + 30 * (d2.month - d1.month) + (a2 - a1)

    def rdiv(num, den):
        q, r = divmod(num, den)
        if 2 * r > den:
            q += 1
        elif 2 * r == den:
            if q % 2 == 1:
                q += 1
        return q

    regular = principal // count
    balance = principal
    result = []
    prev_pay = None
    prev_due = start
    for n in range(1, count + 1):
        due = due_date(n)
        pdate = pay_date(due)
        # step 1
        s1 = 0
        s3 = 0
        for d, a in extras:
            if d < pdate and (prev_pay is None or d > prev_pay):
                s1 += a
            elif d == pdate:
                s3 += a
        used1 = min(s1, balance)
        balance -= used1
        days = days360(prev_due, due)
        interest = rdiv(balance * rate * days, 3600000)
        used3 = min(s3, balance)
        balance -= used3
        if n == count:
            part = balance
        else:
            part = min(regular, balance)
        balance -= part
        result.append({
            "date": pdate.isoformat(),
            "extra": used1 + used3,
            "interest": interest,
            "principal": part,
            "balance": balance,
        })
        if balance == 0:
            break
        prev_pay = pdate
        prev_due = due
    return result
