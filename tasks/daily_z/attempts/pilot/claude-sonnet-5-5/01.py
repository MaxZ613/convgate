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
        d = utc.date()
        totals[d] = totals.get(d, 0) + e["value"]

    first = date.fromisoformat(data["first_day"])
    last = date.fromisoformat(data["last_day"])
    L = data["lookback"]
    res = []
    d = first
    one = timedelta(days=1)
    while d <= last:
        if d not in totals:
            res.append(None)
        else:
            vals = []
            for k in range(1, L + 1):
                x = totals.get(d - timedelta(days=k))
                if x is not None:
                    vals.append(x)
            n = len(vals)
            if n < 2:
                res.append(None)
            else:
                S = sum(vals)
                Q = sum(v * v for v in vals)
                num = n * Q - S * S
                if num == 0:
                    res.append(None)
                else:
                    t = totals[d]
                    # score = ((n*t - S)/n) / sqrt(num/(n(n-1)))
                    val = (n * t - S) / n / math.sqrt(num / (n * (n - 1)))
                    res.append(val)
        d += one
    return res
