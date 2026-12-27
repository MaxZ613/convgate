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
    local = datetime.strptime(local_str, "%Y-%m-%dT%H:%M:%S")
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

    # Span of days to evaluate; baselines may reach back lookback days before first_day.
    n_days = (last_day - first_day).days + 1
    result = []
    for i in range(n_days):
        d = first_day + timedelta(days=i)
        if d not in totals:
            result.append(None)
            continue
        base = []
        for k in range(lookback, 0, -1):
            prev = d - timedelta(days=k)
            if prev in totals:
                base.append(totals[prev])
        if len(base) < 2:
            result.append(None)
            continue
        m = sum(base) / len(base)
        var = sum((x - m) ** 2 for x in base) / (len(base) - 1)
        if var == 0:
            result.append(None)
            continue
        sd = math.sqrt(var)
        result.append((totals[d] - m) / sd)
    return result
