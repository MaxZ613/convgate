from datetime import datetime, timedelta, date
from fractions import Fraction
import math


def _utc_date(at: str) -> date:
    local = datetime.strptime(at[:19], "%Y-%m-%dT%H:%M:%S")
    rest = at[19:]
    if rest == "Z" or rest == "":
        off = 0
    else:
        sign = -1 if rest[0] == "-" else 1
        hh = int(rest[1:3])
        mm = int(rest[4:6])
        off = sign * (hh * 60 + mm)
    utc = local - timedelta(minutes=off)
    return utc.date()


def solve(data):
    events = data.get("events", [])
    first = datetime.strptime(data["first_day"], "%Y-%m-%d").date()
    last = datetime.strptime(data["last_day"], "%Y-%m-%d").date()
    lookback = int(data["lookback"])

    totals = {}
    for ev in events:
        d = _utc_date(ev["at"])
        totals[d] = totals.get(d, 0) + int(ev["value"])

    result = []
    day = first
    one = timedelta(days=1)
    while day <= last:
        if day not in totals:
            result.append(None)
            day += one
            continue
        total = totals[day]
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
        s = sum(base)
        mean = Fraction(s, n)
        ss = sum((Fraction(x) - mean) ** 2 for x in base)
        var = ss / (n - 1)
        if var == 0:
            result.append(None)
        else:
            sd = math.sqrt(float(var))
            result.append((total - float(mean)) / sd)
        day += one
    return result
