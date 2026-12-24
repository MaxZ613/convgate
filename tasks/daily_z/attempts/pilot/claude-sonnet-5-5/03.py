from datetime import datetime, timedelta, date
import math


def solve(data):
    totals = {}
    for e in data["events"]:
        s = e["at"]
        local = datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")
        rest = s[19:]
        if rest == "Z":
            off = timedelta(0)
        else:
            sign = 1 if rest[0] == "+" else -1
            hh = int(rest[1:3])
            mm = int(rest[4:6])
            off = sign * timedelta(hours=hh, minutes=mm)
        utc = local - off
        d = utc.date()
        totals[d] = totals.get(d, 0) + e["value"]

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
            vals = []
            for k in range(1, lb + 1):
                dd = d - timedelta(days=k)
                if dd in totals:
                    vals.append(totals[dd])
            n = len(vals)
            if n < 2:
                res.append(None)
            else:
                s1 = sum(vals)
                s2 = sum(v * v for v in vals)
                ss = n * s2 - s1 * s1
                if ss == 0:
                    res.append(None)
                else:
                    sd = math.sqrt(ss / (n * (n - 1)))
                    res.append((totals[d] - s1 / n) / sd)
        d += one
    return res
