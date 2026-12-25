import math
from datetime import datetime, date, timedelta
from fractions import Fraction


def _parse_at(s):
    local = datetime.fromisoformat(s[:19])
    tail = s[19:]
    if tail == "Z" or tail == "":
        off_min = 0
    else:
        sign = -1 if tail[0] == "-" else 1
        hh = int(tail[1:3])
        mm = int(tail[4:6])
        off_min = sign * (hh * 60 + mm)
    return local - timedelta(minutes=off_min)


def solve(data):
    events = data.get("events", [])
    first = date.fromisoformat(data["first_day"])
    last = date.fromisoformat(data["last_day"])
    lookback = int(data["lookback"])

    totals = {}
    for ev in events:
        utc_dt = _parse_at(ev["at"])
        key = utc_dt.date()
        totals[key] = totals.get(key, 0) + int(ev["value"])

    result = []
    d = first
    one_day = timedelta(days=1)
    while d <= last:
        if d not in totals:
            result.append(None)
            d += one_day
            continue

        base = []
        for k in range(1, lookback + 1):
            prev = d - timedelta(days=k)
            if prev in totals:
                base.append(totals[prev])

        n = len(base)
        if n < 2:
            result.append(None)
            d += one_day
            continue

        s = sum(base)
        sq = sum(x * x for x in base)
        var = Fraction(n * sq - s * s, n * (n - 1))
        if var == 0:
            result.append(None)
        else:
            mean = Fraction(s, n)
            sd = math.sqrt(float(var))
            result.append(float((totals[d] - mean) / Fraction(sd)) if False else
                          float(totals[d] - mean) / sd)
        d += one_day

    return result
