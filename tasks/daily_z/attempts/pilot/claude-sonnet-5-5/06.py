import math
from datetime import datetime, timedelta, date


def solve(data):
    totals = {}
    for ev in data.get("events", []):
        s = ev["at"]
        local = datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]),
                         int(s[11:13]), int(s[14:16]), int(s[17:19]))
        rest = s[19:]
        if rest == "Z":
            off = 0
        else:
            sign = 1 if rest[0] == "+" else -1
            off = sign * (int(rest[1:3]) * 60 + int(rest[4:6]))
        utc = local - timedelta(minutes=off)
        k = utc.date().toordinal()
        totals[k] = totals.get(k, 0) + ev["value"]

    fd = date.fromisoformat(data["first_day"]).toordinal()
    ld = date.fromisoformat(data["last_day"]).toordinal()
    lb = data["lookback"]
    out = []
    for d in range(fd, ld + 1):
        if d not in totals:
            out.append(None)
            continue
        base = [totals[k] for k in range(d - lb, d) if k in totals]
        n = len(base)
        if n < 2:
            out.append(None)
            continue
        S = sum(base)
        ss = sum(x * x for x in base)
        num = n * ss - S * S
        if num == 0:
            out.append(None)
            continue
        var = num / (n * (n - 1))
        sd = math.sqrt(var)
        diff = (totals[d] * n - S) / n
        out.append(diff / sd)
    return out
