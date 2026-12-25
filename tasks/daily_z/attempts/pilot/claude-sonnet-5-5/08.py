import math
from datetime import datetime, timedelta, date


def solve(data):
    totals = {}
    for ev in data["events"]:
        s = ev["at"]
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
        totals[d] = totals.get(d, 0) + ev["value"]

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
                dd = d - timedelta(days=k)
                if dd in totals:
                    base.append(totals[dd])
            n = len(base)
            if n < 2:
                res.append(None)
            else:
                S = sum(base)
                Q = sum(x * x for x in base)
                var_num = n * Q - S * S
                if var_num <= 0:
                    res.append(None)
                else:
                    t = totals[d]
                    num = n * t - S  # (t - mean) * n
                    # entry = num/n / sqrt(var_num/(n(n-1)))
                    val = (num / n) * math.sqrt(n * (n - 1) / var_num)
                    res.append(val)
        d += one
    return res
