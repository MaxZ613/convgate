from datetime import datetime, date, timedelta
import math


def _parse_utc_date(at):
    local = datetime.strptime(at[:19], "%Y-%m-%dT%H:%M:%S")
    off = at[19:]
    if off == "Z" or off == "":
        minutes = 0
    else:
        sign = -1 if off[0] == "-" else 1
        hh = int(off[1:3])
        mm = int(off[4:6])
        minutes = sign * (hh * 60 + mm)
    utc = local - timedelta(minutes=minutes)
    return utc.date()


def solve(data):
    totals = {}
    for ev in data.get("events", []):
        d = _parse_utc_date(ev["at"])
        totals[d] = totals.get(d, 0) + int(ev["value"])

    first = date.fromisoformat(data["first_day"])
    last = date.fromisoformat(data["last_day"])
    lookback = int(data["lookback"])

    result = []
    d = first
    one = timedelta(days=1)
    while d <= last:
        if d not in totals:
            result.append(None)
        else:
            base = []
            for k in range(1, lookback + 1):
                prev = d - timedelta(days=k)
                if prev in totals:
                    base.append(totals[prev])
            n = len(base)
            if n < 2 or all(x == base[0] for x in base):
                result.append(None)
            else:
                mean = sum(base) / n
                var = sum((x - mean) ** 2 for x in base) / (n - 1)
                std = math.sqrt(var)
                if std == 0:
                    result.append(None)
                else:
                    result.append((totals[d] - mean) / std)
        d += one
    return result
