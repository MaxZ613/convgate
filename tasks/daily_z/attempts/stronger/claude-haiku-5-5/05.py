from datetime import datetime, timedelta, date
import math


def _parse_utc_date(at):
    # at: "YYYY-MM-DDTHH:MM:SS" followed by Z, +HH:MM or -HH:MM
    if at.endswith("Z"):
        local_str = at[:-1]
        offset_min = 0
    else:
        local_str = at[:-6]
        sign_char = at[-6]
        hh = int(at[-5:-3])
        mm = int(at[-2:])
        total = hh * 60 + mm
        offset_min = total if sign_char == "+" else -total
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
        d = _parse_utc_date(ev["at"])
        totals[d] = totals.get(d, 0) + int(ev["value"])

    # Days to consider for baselines: from (first_day - lookback) to last_day.
    span_start = first_day - timedelta(days=lookback)
    result = []
    cur = first_day
    while cur <= last_day:
        if cur not in totals:
            result.append(None)
            cur += timedelta(days=1)
            continue
        base = []
        k = 1
        while len(base) < lookback:
            pd = cur - timedelta(days=k)
            k += 1
            if pd < span_start:
                break
            if pd in totals:
                base.append(totals[pd])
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
