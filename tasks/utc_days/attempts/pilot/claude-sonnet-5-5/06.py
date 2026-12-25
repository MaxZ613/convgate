from datetime import datetime, timedelta, date

def solve(data):
    events = data.get("events", []) or []
    first = date.fromisoformat(data["first_day"])
    last = date.fromisoformat(data["last_day"])

    totals = {}
    for ev in events:
        at = ev["at"]
        v = ev["value"]
        if isinstance(v, float):
            v = int(v)
        year = int(at[0:4])
        month = int(at[5:7])
        day = int(at[8:10])
        hh = int(at[11:13])
        mm = int(at[14:16])
        ss = int(at[17:19])
        local = datetime(year, month, day, hh, mm, ss)
        suffix = at[19:]
        if suffix in ("Z", "z"):
            off = timedelta(0)
        else:
            sign = -1 if suffix[0] == "-" else 1
            oh = int(suffix[1:3])
            om = int(suffix[4:6])
            off = sign * timedelta(hours=oh, minutes=om)
        utc = local - off
        d = utc.date()
        totals[d] = totals.get(d, 0) + v

    result = []
    cur = first
    one = timedelta(days=1)
    while cur <= last:
        result.append([cur.isoformat(), totals.get(cur, 0)])
        cur += one
    return result
