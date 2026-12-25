import math
from datetime import datetime, timedelta, date


def solve(data):
    totals = {}
    for ev in data["events"]:
        s = ev["at"]
        v = ev["value"]
        local = datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")
        rest = s[19:]
        if rest == "Z":
            off = 0
        else:
            sign = 1 if rest[0] == "+" else -1
            hh = int(rest[1:3])
            mm = int(rest[4:6])
            off = sign * (hh * 60 + mm)
        utc = local - timedelta(minutes=off)
        d = utc.date()
        totals[d] = totals.get(d, 0) + v

    first = date.fromisoformat(data["first_day"])
    last = date.fromisoformat(data["last_day"])
    lb = data["lookback"]

    res = []
    d = first
    one = timedelta(days=1)
    while d <= last:
        if d not in totals:
            res.append(None)
        else:
            base = []
            for k in range(1, lb + 1):
                x = totals.get(d - timedelta(days=k))
                if x is not None:
                    base.append(x)
            n = len(base)
            if n < 2 or min(base) == max(base):
                res.append(None)
            else:
                S = sum(base)
                Q = sum(x * x for x in base)
                num = n * Q - S * S
                var = num / (n * (n - 1))
                sd = math.sqrt(var)
                res.append((totals[d] * n - S) / n / sd)
        d += one
    return res
