from datetime import datetime, timedelta, date
from fractions import Fraction
import math


def _parse_offset(s):
    if s == "Z":
        return timedelta(0)
    sign = 1 if s[0] == "+" else -1
    hh, mm = s[1:].split(":")
    return sign * timedelta(hours=int(hh), minutes=int(mm))


def solve(data):
    events = data.get("events", [])
    first_day = date.fromisoformat(data["first_day"])
    last_day = date.fromisoformat(data["last_day"])
    lookback = int(data["lookback"])

    totals = {}
    for ev in events:
        at = ev["at"]
        # Split off the offset: it is the trailing 'Z', '+HH:MM' or '-HH:MM'.
        if at.endswith("Z"):
            local_s, off_s = at[:-1], "Z"
        else:
            local_s, off_s = at[:-6], at[-6:]
        local = datetime.fromisoformat(local_s)
        utc = local - _parse_offset(off_s)
        d = utc.date()
        totals[d] = totals.get(d, 0) + int(ev["value"])

    result = []
    one = timedelta(days=1)
    d = first_day
    while d <= last_day:
        if d not in totals:
            result.append(None)
        else:
            base = []
            for k in range(1, lookback + 1):
                x = d - k * one
                if x in totals:
                    base.append(totals[x])
            n = len(base)
            if n < 2:
                result.append(None)
            else:
                s = sum(base)
                mean = Fraction(s, n)
                var = sum((Fraction(v) - mean) ** 2 for v in base) / (n - 1)
                if var == 0:
                    result.append(None)
                else:
                    diff = totals[d] - mean
                    result.append(float(diff) / math.sqrt(float(var)))
        d += one
    return result
