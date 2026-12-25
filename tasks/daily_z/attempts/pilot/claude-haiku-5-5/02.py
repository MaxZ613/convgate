from datetime import datetime, timedelta, date
from fractions import Fraction
import math


def _offset(s):
    if s == "Z":
        return timedelta(0)
    sign = -1 if s[0] == "-" else 1
    hh, mm = s[1:].split(":")
    return sign * timedelta(hours=int(hh), minutes=int(mm))


def solve(data):
    totals = {}
    for ev in data.get("events", []):
        at = ev["at"]
        local = datetime.fromisoformat(at[:19])
        utc = local - _offset(at[19:])
        day = utc.date()
        totals[day] = totals.get(day, 0) + int(ev["value"])

    first = date.fromisoformat(data["first_day"])
    last = date.fromisoformat(data["last_day"])
    lookback = int(data["lookback"])

    out = []
    d = first
    one = timedelta(days=1)
    while d <= last:
        if d not in totals:
            out.append(None)
            d += one
            continue
        base = []
        for k in range(1, lookback + 1):
            prev = d - k * one
            if prev in totals:
                base.append(totals[prev])
        n = len(base)
        if n < 2:
            out.append(None)
            d += one
            continue
        S = Fraction(sum(base))
        Q = Fraction(sum(x * x for x in base))
        var = (Q - S * S / n) / (n - 1)
        if var == 0:
            out.append(None)
        else:
            mean = S / n
            val = (Fraction(totals[d]) - mean) / Fraction(var)
            # divide by sqrt(var) in float space for the final value
            out.append(float(Fraction(totals[d]) - mean) / math.sqrt(float(var)))
        d += one
    return out
