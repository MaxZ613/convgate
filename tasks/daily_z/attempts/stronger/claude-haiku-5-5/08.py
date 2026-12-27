from datetime import datetime, timedelta, date
from math import sqrt


def _utc_date(at):
    # at: "YYYY-MM-DDTHH:MM:SS" followed by Z or +HH:MM / -HH:MM
    if at.endswith("Z"):
        local_part = at[:-1]
        offset_min = 0
    else:
        local_part = at[:-6]
        sign_char = at[-6]
        hh = int(at[-5:-3])
        mm = int(at[-2:])
        offset_min = hh * 60 + mm
        if sign_char == "-":
            offset_min = -offset_min
    local_dt = datetime.strptime(local_part, "%Y-%m-%dT%H:%M:%S")
    utc_dt = local_dt - timedelta(minutes=offset_min)
    return utc_dt.date()


def solve(data):
    events = data["events"]
    first_day = date.fromisoformat(data["first_day"])
    last_day = date.fromisoformat(data["last_day"])
    lookback = int(data["lookback"])

    totals = {}
    for ev in events:
        d = _utc_date(ev["at"])
        totals[d] = totals.get(d, 0) + int(ev["value"])

    # Compute the range of days we need totals for: from first_day minus lookback
    # up to last_day, so baselines for early days are available.
    start = first_day - timedelta(days=lookback)
    result = []
    cur = first_day
    one = timedelta(days=1)
    while cur <= last_day:
        if cur not in totals:
            result.append(None)
            cur += one
            continue
        base = []
        for k in range(1, lookback + 1):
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
                result.append((totals[cur] - mean) / sqrt(var))
        cur += one
    return result
