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
                v = totals.get(d - timedelta(days=k))
                if v is not None:
                    vals.append(v)
            n = len(vals)
            if n < 2:
                out.append(None)
            else:
                s1 = sum(vals)
                s2 = sum(v * v for v in vals)
                num = n * s2 - s1 * s1
                if num == 0:
                    out.append(None)
                else:
                    sd = math.sqrt(num / (n * (n - 1)))
                    out.append((totals[d] - s1 / n) / sd)
        d += one
    return out
