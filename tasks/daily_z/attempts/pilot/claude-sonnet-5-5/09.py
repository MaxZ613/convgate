import math
from datetime import datetime, timedelta, date


def solve(data):
    totals = {}
    for e in data["events"]:
        s = e["at"]
        local = datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]),
                         int(s[11:13]), int(s[14:16]), int(s[17:19]))
        rest = s[19:]
        if rest == "Z":
            off = 0
        else:
            sign = 1 if rest[0] == "+" else -1
            off = sign * (int(rest[1:3]) * 60 + int(rest[4:6]))
        utc = local - timedelta(minutes=off)
        d = utc.date()
        totals[d] = totals.get(d, 0) + e["value"]

    fd = date.fromisoformat(data["first_day"])
    ld = date.fromisoformat(data["last_day"])
    lb = data["lookback"]
    res = []
    d = fd
    one = timedelta(days=1)
    while d <= ld:
        if d not in totals:
            res.append(None)
        else:
            vals = []
            for k in range(1, lb + 1):
                v = totals.get(d - timedelta(days=k))
                if v is not None:
                    vals.append(v)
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
                    var = num / (n * (n - 1))
                    res.append(((n * t - S) / n) / math.sqrt(var))
        d += one
    return res
