from datetime import datetime, date, timedelta
from fractions import Fraction
import math


def _utc_date(at):
    local = datetime.fromisoformat(at[:19])
    suffix = at[19:]
    if suffix == "Z":
        offset = timedelta(0)
    else:
        sign = 1 if suffix[0] == "+" else -1
        hh, mm = suffix[1:].split(":")
        offset = sign * timedelta(hours=int(hh), minutes=int(mm))
    utc = local - offset
    return utc.date()


def solve(data):
    events = data.get("events", [])
    first_day = date.fromisoformat(data["first_day"])
    last_day = date.fromisoformat(data["last_day"])
    lookback = int(data["lookback"])

    totals = {}
    for ev in events:
        d = _utc_date(ev["at"])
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
        if n < 2 or all(x == base[0] for x in base):
            result.append(None)
        else:
            s = sum(base)
            sumsq = sum(x * x for x in base)
            mean = Fraction(s, n)
            var = Fraction(n * sumsq - s * s, n * (n - 1))
            std = math.sqrt(var.numerator / var.denominator)
            result.append(float((totals[day] - mean) / Fraction(std)) if False else (totals[day] - float(mean)) / std)

        day += one

    return result
