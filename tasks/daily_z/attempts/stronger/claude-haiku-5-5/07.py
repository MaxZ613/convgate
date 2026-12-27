from datetime import datetime, timedelta, date
import math


def _utc_date(at):
    # at: "YYYY-MM-DDTHH:MM:SS" followed by Z or +HH:MM / -HH:MM
    if at.endswith("Z"):
        local_str = at[:-1]
        offset_min = 0
    else:
        local_str = at[:-6]
        sign_char = at[-6]
        hh = int(at[-5:-3])
        mm = int(at[-2:])
        off = hh * 60 + mm
        offset_min = off if sign_char == "+" else -off
    local_dt = datetime.strptime(local_str, "%Y-%m-%dT%H:%M:%S")
    utc_dt = local_dt - timedelta(minutes=offset_min)
    return utc_dt.date()


def solve(data):
    events = data["events"]
    first = date.fromisoformat(data["first_day"])
    last = date.fromisoformat(data["last_day"])
    lookback = int(data["lookback"])

    totals = {}
    for ev in events:
        d = _utc_date(ev["at"])
        totals[d] = totals.get(d, 0) + int(ev["value"])

    # Start early enough to cover baselines of events before first_day.
    # Events before first_day are already in totals; we only need the
    # day range from first - lookback to last for baseline lookups.
    result = []
    total_days = (last - first).days + 1
    for i in range(total_days):
        d = first + timedelta(days=i)
        if d not in totals:
            result.append(None)
            continue
        base = []
        for k in range(lookback, 0, -1):
            prev = d - timedelta(days=k)
            if prev in totals:
                base.append(totals[prev])
        n = len(base)
        if n < 2:
            result.append(None)
            continue
        mean = sum(base) / n
        var = sum((x - mean) ** 2 for x in base) / (n - 1)
        if var == 0:
            result.append(None)
            continue
        sd = math.sqrt(var)
        result.append((totals[d] - mean) / sd)
    return result
