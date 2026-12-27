from datetime import datetime, timedelta, timezone, date
import math


def _parse_at(s):
    # s: YYYY-MM-DDTHH:MM:SS followed by Z or +HH:MM / -HH:MM
    if s.endswith("Z"):
        local_str = s[:-1]
        offset_min = 0
    else:
        local_str = s[:-6]
        sign_char = s[-6]
        hh = int(s[-5:-3])
        mm = int(s[-2:])
        offset_min = hh * 60 + mm
        if sign_char == "-":
            offset_min = -offset_min
    local_dt = datetime.strptime(local_str, "%Y-%m-%dT%H:%M:%S")
    utc_dt = local_dt - timedelta(minutes=offset_min)
    return utc_dt.date()


def solve(data):
    events = data.get("events", [])
    first_day = date.fromisoformat(data["first_day"])
    last_day = date.fromisoformat(data["last_day"])
    lookback = int(data["lookback"])

    totals = {}
    for ev in events:
        d = _parse_at(ev["at"])
        totals[d] = totals.get(d, 0) + int(ev["value"])

    # Span of days we need to consider for baselines: from first_day - lookback to last_day.
    result = []
    cur = first_day
    one = timedelta(days=1)
    while cur <= last_day:
        if cur not in totals:
            result.append(None)
        else:
            base = []
            for k in range(lookback, 0, -1):
                dd = cur - timedelta(days=k)
                if dd in totals:
                    base.append(totals[dd])
            n = len(base)
            if n < 2:
                result.append(None)
            else:
                mean = sum(base) / n
                var = sum((x - mean) ** 2 for x in base) / (n - 1)
                if var == 0:
                    result.append(None)
                else:
                    sd = math.sqrt(var)
                    result.append((totals[cur] - mean) / sd)
        cur += one
    return result
