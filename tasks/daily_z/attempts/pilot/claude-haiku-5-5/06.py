from datetime import datetime, date, timedelta, timezone
import math


def solve(data):
    events = data.get("events", [])
    first_day = date.fromisoformat(data["first_day"])
    last_day = date.fromisoformat(data["last_day"])
    lookback = int(data["lookback"])

    totals = {}
    for ev in events:
        at = ev["at"]
        local = datetime.fromisoformat(at[:19])
        tail = at[19:]
        if tail == "Z" or tail == "":
            offset_min = 0
        else:
            sign = 1 if tail[0] == "+" else -1
            hh = int(tail[1:3])
            mm = int(tail[4:6])
            offset_min = sign * (hh * 60 + mm)
        utc = local - timedelta(minutes=offset_min)
        d = utc.date()
        totals[d] = totals.get(d, 0) + int(ev["value"])

    result = []
    n_days = (last_day - first_day).days + 1
    for i in range(n_days):
        d = first_day + timedelta(days=i)
        if d not in totals:
            result.append(None)
            continue
        base = []
        for k in range(1, lookback + 1):
            prev = d - timedelta(days=k)
            if prev in totals:
                base.append(totals[prev])
        n = len(base)
        if n < 2:
            result.append(None)
            continue
        if all(x == base[0] for x in base):
            result.append(None)
            continue
        mean = sum(base) / n
        var = sum((x - mean) ** 2 for x in base) / (n - 1)
        std = math.sqrt(var)
        result.append((totals[d] - mean) / std)
    return result
