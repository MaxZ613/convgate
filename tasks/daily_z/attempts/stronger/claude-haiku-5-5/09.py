from datetime import datetime, timedelta, date
import math


def _parse_utc(at):
    # at: "YYYY-MM-DDTHH:MM:SS" followed by Z or +HH:MM / -HH:MM
    if at.endswith("Z"):
        local_str = at[:-1]
        offset_min = 0
    else:
        local_str = at[:-6]
        sign_char = at[-6]
        hh = int(at[-5:-3])
        mm = int(at[-2:])
        offset_min = hh * 60 + mm
        if sign_char == "-":
            offset_min = -offset_min
    local_dt = datetime.strptime(local_str, "%Y-%m-%dT%H:%M:%S")
    utc_dt = local_dt - timedelta(minutes=offset_min)
    return utc_dt


def solve(data):
    events = data.get("events", [])
    first_day = date.fromisoformat(data["first_day"])
    last_day = date.fromisoformat(data["last_day"])
    lookback = int(data["lookback"])

    totals = {}
    for ev in events:
        utc_dt = _parse_utc(ev["at"])
        d = utc_dt.date()
        totals[d] = totals.get(d, 0) + int(ev["value"])

    result = []
    cur = first_day
    one = timedelta(days=1)
    while cur <= last_day:
        if cur not in totals:
            result.append(None)
        else:
            total = totals[cur]
            base = []
            for k in range(lookback, 0, -1):
                prev = cur - timedelta(days=k)
                if prev in totals:
                    base.append(totals[prev])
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
                    result.append((total - mean) / sd)
        cur += one
    return result
