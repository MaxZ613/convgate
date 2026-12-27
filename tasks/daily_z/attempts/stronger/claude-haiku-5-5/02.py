from datetime import datetime, timedelta, timezone, date
import math


def _parse_at(s):
    # s: YYYY-MM-DDTHH:MM:SS followed by Z or +HH:MM / -HH:MM
    if s.endswith("Z"):
        local_str = s[:-1]
        off_minutes = 0
    else:
        local_str = s[:-6]
        sign_char = s[-6]
        hh = int(s[-5:-3])
        mm = int(s[-2:])
        off_minutes = hh * 60 + mm
        if sign_char == "-":
            off_minutes = -off_minutes
    local_dt = datetime.strptime(local_str, "%Y-%m-%dT%H:%M:%S")
    utc_dt = local_dt - timedelta(minutes=off_minutes)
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

    # Calendar days from earliest needed (first_day - lookback) through last_day
    span_start = first_day - timedelta(days=lookback)
    result = []
    cur = first_day
    while cur <= last_day:
        if cur not in totals:
            result.append(None)
            cur += timedelta(days=1)
            continue
        base = []
        for k in range(lookback, 0, -1):
            bd = cur - timedelta(days=k)
            if bd in totals:
                base.append(totals[bd])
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
        cur += timedelta(days=1)
    return result
