import math
from datetime import datetime, timedelta, date


def solve(data):
    totals = {}
    for e in data.get("events", []):
        s = e["at"]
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
        o = utc.date().toordinal()
        totals[o] = totals.get(o, 0) + e["value"]

    first = date.fromisoformat(data["first_day"]).toordinal()
    last = date.fromisoformat(data["last_day"]).toordinal()
    lb = data["lookback"]

    res = []
    for d in range(first, last + 1):
        if d not in totals:
            res.append(None)
            continue
        base = [totals[k] for k in range(d - lb, d) if k in totals]
        n = len(base)
        if n < 2:
            res.append(None)
            continue
        S = sum(base)
        Q = sum(x * x for x in base)
        num = n * Q - S * S
        if num == 0:
            res.append(None)
            continue
        # var = num / (n*(n-1))
        t = totals[d]
        diff = (t * n - S) / n
        sd = math.sqrt(num / (n * (n - 1)))
        res.append(diff / sd)
    return res
