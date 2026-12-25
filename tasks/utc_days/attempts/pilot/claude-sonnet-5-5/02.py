from datetime import datetime, timedelta, date

def solve(data):
    totals = {}
    for ev in data.get("events", []) or []:
        at = ev["at"]
        v = ev["value"]
        y = int(at[0:4]); mo = int(at[5:7]); d = int(at[8:10])
        h = int(at[11:13]); mi = int(at[14:16]); s = int(at[17:19])
        rest = at[19:]
        if rest in ("Z", "z") or rest == "":
            off = 0
        else:
            sign = 1 if rest[0] == "+" else -1
            oh = int(rest[1:3]); om = int(rest[4:6])
            off = sign * (oh * 60 + om)
        local = datetime(y, mo, d, h, mi, s)
        utc = local - timedelta(minutes=off)
        key = utc.date()
        totals[key] = totals.get(key, 0) + v

    fd = date.fromisoformat(data["first_day"])
    ld = date.fromisoformat(data["last_day"])
    out = []
    cur = fd
    one = timedelta(days=1)
    while cur <= ld:
        out.append([cur.isoformat(), int(totals.get(cur, 0))])
        cur += one
    return out
