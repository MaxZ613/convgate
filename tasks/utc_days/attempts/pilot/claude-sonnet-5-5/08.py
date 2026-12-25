from datetime import datetime, timedelta, date

def solve(data):
    events = data.get("events", []) or []
    first = date.fromisoformat(data["first_day"])
    last = date.fromisoformat(data["last_day"])

    totals = {}
    for ev in events:
        s = ev["at"]
        v = ev["value"]
        if isinstance(v, float) and v == int(v):
            v = int(v)
        y = int(s[0:4])
        mo = int(s[5:7])
        d = int(s[8:10])
        h = int(s[11:13])
        mi = int(s[14:16])
        se = int(s[17:19])
        rest = s[19:]
        if rest in ("Z", "z"):
            off = timedelta(0)
        else:
            sign = -1 if rest[0] == "-" else 1
            oh = int(rest[1:3])
            om = int(rest[4:6])
            off = sign * timedelta(hours=oh, minutes=om)
        local = datetime(y, mo, d, h, mi, se)
        utc = local - off
        day = utc.date()
        totals[day] = totals.get(day, 0) + v

    result = []
    cur = first
    one = timedelta(days=1)
    while cur <= last:
        result.append([cur.isoformat(), totals.get(cur, 0)])
        cur += one
    return result
