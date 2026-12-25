from datetime import datetime, timedelta, date

def solve(data):
    totals = {}
    for ev in data.get("events", []):
        at = ev["at"]
        v = ev["value"]
        base = datetime(int(at[0:4]), int(at[5:7]), int(at[8:10]),
                        int(at[11:13]), int(at[14:16]), int(at[17:19]))
        rest = at[19:]
        if rest in ("Z", "z") or rest == "":
            off = 0
        else:
            sign = -1 if rest[0] == "-" else 1
            hh = int(rest[1:3])
            mm = int(rest[4:6])
            off = sign * (hh * 60 + mm)
        utc = base - timedelta(minutes=off)
        d = utc.date()
        totals[d] = totals.get(d, 0) + v

    fd = date.fromisoformat(data["first_day"])
    ld = date.fromisoformat(data["last_day"])
    out = []
    cur = fd
    one = timedelta(days=1)
    while cur <= ld:
        out.append([cur.isoformat(), int(totals.get(cur, 0))])
        cur += one
    return out
