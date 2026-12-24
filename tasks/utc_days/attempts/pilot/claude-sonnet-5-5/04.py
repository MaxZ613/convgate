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
        y = int(at[0:4]); mo = int(at[5:7]); d = int(at[8:10])
        h = int(at[11:13]); mi = int(at[14:16]); s = int(at[17:19])
        rest = at[19:]
        local = datetime(y, mo, d, h, mi, s)
        if rest in ("Z", "z") or rest == "":
            off = timedelta(0)
        else:
            sign = -1 if rest[0] == "-" else 1
            oh = int(rest[1:3]); om = int(rest[4:6])
            off = sign * timedelta(hours=oh, minutes=om)
        utc = local - off
        dd = utc.date()
        totals[dd] = totals.get(dd, 0) + v
    out = []
    cur = first
    one = timedelta(days=1)
    while cur <= last:
        out.append([cur.isoformat(), totals.get(cur, 0)])
        cur += one
    return out
