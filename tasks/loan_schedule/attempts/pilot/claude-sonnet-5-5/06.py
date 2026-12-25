import datetime
import calendar


def solve(data):
    principal = data["principal"]
    rate = data["rate"]
    start = datetime.date.fromisoformat(data["start"])
    first_due = datetime.date.fromisoformat(data["first_due"])
    every = data["every"]
    count = data["count"]
    holidays = set(datetime.date.fromisoformat(h) for h in data["holidays"])
    extras = [(datetime.date.fromisoformat(e["date"]), e["amount"]) for e in data["extras"]]

    def is_work(d):
        return d.weekday() < 5 and d not in holidays

    def due_date(n):
        total = first_due.year * 12 + (first_due.month - 1) + (n - 1) * every
        y, m = divmod(total, 12)
        m += 1
        d = min(first_due.day, calendar.monthrange(y, m)[1])
        return datetime.date(y, m, d)

    def pay_date(due):
        if is_work(due):
            return due
        nx = due
        while True:
            nx += datetime.timedelta(days=1)
            if is_work(nx):
                break
        if (nx.year, nx.month) == (due.year, due.month):
            return nx
        pv = due
        while True:
            pv -= datetime.timedelta(days=1)
            if is_work(pv):
                return pv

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

    def rdiv(num, den):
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
        pdate = pay_date(due)
        used = 0
        # step 1
        for d, a in extras:
            if d < pdate and (prev_pay is None or d > prev_pay):
                take = min(a, balance)
                balance -= take
                used += take
        # step 2
        days = days360(prev_due, due)
        interest = rdiv(balance * rate * days, 3600000)
        # step 3
        for d, a in extras:
            if d == pdate:
                take = min(a, balance)
                balance -= take
                used += take
        # step 4
        if n == count:
            part = balance
        else:
            part = min(regular, balance)
        balance -= part
        result.append({
            "date": pdate.isoformat(),
            "extra": used,
            "interest": interest,
            "principal": part,
            "balance": balance,
        })
        if balance == 0:
            break
        prev_pay = pdate
        prev_due = due
    return result
