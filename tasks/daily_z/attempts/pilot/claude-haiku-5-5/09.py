from datetime import datetime, timedelta, date
from fractions import Fraction
import math


def solve(data):
    events = data.get("events", [])
    first_day = date.fromisoformat(data["first_day"])
    last_day = date.fromisoformat(data["last_day"])
    lookback = int(data["lookback"])

    totals = {}
    for ev in events:
        s = ev["at"]
        value = int(ev["value"])
        if s.endswith("Z"):
            local_str = s[:-1]
            offset_min = 0
        else:
            local_str = s[:-6]
            sign = 1 if s[-6] == "+" else -1
            hh = int(s[-5:-3])
            mm = int(s[-2:])
            offset_min = sign * (hh * 60 + mm)
        local_dt = datetime.fromisoformat(local_str)
        utc_dt = local_dt - timedelta(minutes=offset_min)
        d = utc_dt.date()
        totals[d] = totals.get(d, 0) + value

    result = []
    one = timedelta(days=1)
    d = first_day
    while d <= last_day:
        if d not in totals:
            result.append(None)
        else:
            base = []
            for k in range(1, lookback + 1):
                prev = d - timedelta(days=k)
                if prev in totals:
                    base.append(totals[prev])
            n = len(base)
            if n < 2:
                result.append(None)
            else:
                s_sum = sum(base)
                mean = Fraction(s_sum, n)
                var = sum((Fraction(x) - mean) ** 2 for x in base) / (n - 1)
                if var == 0:
                    result.append(None)
                else:
                    sd = math.sqrt(float(var))
                    result.append(float(Fraction(totals[d]) - mean) / sd)
        d = d + one
    return result
