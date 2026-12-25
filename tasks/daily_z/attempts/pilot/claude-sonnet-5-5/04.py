import math
from datetime import datetime, timedelta, date


def solve(data):
    totals = {}
    for e in data.get("events", []):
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

    def pd(x):
        return date(int(x[0:4]), int(x[5:7]), int(x[8:10]))

    first = pd(data["first_day"])
    last = pd(data["last_day"])
    lb = data["lookback"]
    out = []
    d = first
    one = timedelta(days=1)
    while d <= last:
        if d not in totals:
            out.append(None)
        else:
            vals = []
            for k in range(1, lb + 1):
                dd = d - timedelta(days=k)
                if dd in totals:
                    vals.append(totals[dd])
            n = len(vals)
            if n < 2:
                out.append(None)
            else:
                S = sum(vals)
                Q = sum(v * v for v in vals)
                num = n * Q - S * S
                if num == 0:
                    out.append(None)
                else:
                    var = num / (n * (n - 1))
                    sd = math.sqrt(var)
                    out.append((totals[d] - S / n) / sd)
        d += one
    return out
