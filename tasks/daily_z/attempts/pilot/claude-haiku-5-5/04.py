import math
from datetime import datetime, timedelta, date
from fractions import Fraction


def solve(data):
    totals = {}
    for ev in data.get("events", []):
        s = ev["at"]
        val = int(ev["value"])
        local = datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")
        tail = s[19:]
        if tail == "Z" or tail == "":
            off_min = 0
        else:
            sign = -1 if tail[0] == "-" else 1
            hh = int(tail[1:3])
            mm = int(tail[4:6])
            off_min = sign * (hh * 60 + mm)
        utc = local - timedelta(minutes=off_min)
        d = utc.date()
        totals[d] = totals.get(d, 0) + val

    first = datetime.strptime(data["first_day"], "%Y-%m-%d").date()
    last = datetime.strptime(data["last_day"], "%Y-%m-%d").date()
    lookback = int(data["lookback"])

    result = []
    day = first
    one = timedelta(days=1)
    while day <= last:
        if day not in totals:
            result.append(None)
            day += one
            continue

        base = []
        for k in range(1, lookback + 1):
            prev = day - timedelta(days=k)
            if prev in totals:
                base.append(totals[prev])

        n = len(base)
        if n < 2:
            result.append(None)
            day += one
            continue

        s1 = sum(base)
        s2 = sum(x * x for x in base)
        mean = Fraction(s1, n)
        var = (Fraction(s2) - n * mean * mean) / (n - 1)
        if var == 0:
            result.append(None)
        else:
            diff = Fraction(totals[day]) - mean
            result.append(float(diff) / math.sqrt(float(var)))
        day += one

    return result
