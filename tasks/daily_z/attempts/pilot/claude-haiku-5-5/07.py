from datetime import datetime, timedelta, date
from fractions import Fraction
import math


def _parse_at(s):
    local = datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")
    tz = s[19:]
    if tz == "Z" or tz == "":
        offset_min = 0
    else:
        sign = 1 if tz[0] == "+" else -1
        hh, mm = tz[1:].split(":")
        offset_min = sign * (int(hh) * 60 + int(mm))
    utc = local - timedelta(minutes=offset_min)
    return utc.date()


def solve(data):
    events = data.get("events", [])
    first_day = date.fromisoformat(data["first_day"])
    last_day = date.fromisoformat(data["last_day"])
    lookback = int(data["lookback"])

    totals = {}
    for ev in events:
        d = _parse_at(ev["at"])
        totals[d] = totals.get(d, 0) + int(ev["value"])

    result = []
    day = first_day
    one = timedelta(days=1)
    while day <= last_day:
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

        s = sum(base)
        mean = Fraction(s, n)
        sq = sum(x * x for x in base)
        var = (Fraction(sq) - n * mean * mean) / (n - 1)
        if var == 0:
            result.append(None)
        else:
            sd = math.sqrt(float(var))
            result.append(float(Fraction(totals[day]) - mean) / sd)

        day += one

    return result
