from datetime import datetime, date, timedelta


def solve(data):
    first = date.fromisoformat(data["first_day"])
    last = date.fromisoformat(data["last_day"])

    totals = {}
    for ev in data.get("events", []):
        s = ev["at"]
        local = datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")
        rest = s[19:]
        offset_minutes = 0
        if rest and rest[0] in "+-":
            sign = 1 if rest[0] == "+" else -1
            hh = int(rest[1:3])
            mm = int(rest[4:6])
            offset_minutes = sign * (hh * 60 + mm)
        utc = local - timedelta(minutes=offset_minutes)
        d = utc.date()
        if first <= d <= last:
            totals[d] = totals.get(d, 0) + int(ev["value"])

    result = []
    cur = first
    while cur <= last:
        result.append([cur.isoformat(), int(totals.get(cur, 0))])
        cur += timedelta(days=1)
    return result
