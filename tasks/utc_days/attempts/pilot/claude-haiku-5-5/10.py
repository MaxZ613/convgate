from datetime import datetime, timedelta, date


def solve(data):
    totals = {}
    for ev in data.get("events", []):
        at = ev["at"]
        value = int(ev["value"])
        base = datetime.strptime(at[:19], "%Y-%m-%dT%H:%M:%S")
        tail = at[19:]
        if tail == "" or tail == "Z":
            off_min = 0
        else:
            sign = 1 if tail[0] == "+" else -1
            hh = int(tail[1:3])
            mm = int(tail[4:6])
            off_min = sign * (hh * 60 + mm)
        utc = base - timedelta(minutes=off_min)
        key = utc.date()
        totals[key] = totals.get(key, 0) + value

    first = date.fromisoformat(data["first_day"])
    last = date.fromisoformat(data["last_day"])
    result = []
    d = first
    one = timedelta(days=1)
    while d <= last:
        result.append([d.isoformat(), int(totals.get(d, 0))])
        d += one
    return result
