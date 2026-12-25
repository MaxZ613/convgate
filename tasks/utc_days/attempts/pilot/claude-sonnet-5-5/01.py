from datetime import datetime, timedelta, date

def solve(data):
    totals = {}
    for ev in data.get("events", []):
        at = ev["at"]
        v = ev["value"]
        if isinstance(v, float):
            v = int(v)
        local = datetime(int(at[0:4]), int(at[5:7]), int(at[8:10]),
                         int(at[11:13]), int(at[14:16]), int(at[17:19]))
        rest = at[19:]
        if rest in ("Z", "z") or rest == "":
            off = timedelta(0)
        else:
            sign = -1 if rest[0] == "-" else 1
            hh = int(rest[1:3])
            mm = int(rest[4:6])
            off = sign * timedelta(hours=hh, minutes=mm)
        utc = local - off
        d = utc.date()
        totals[d] = totals.get(d, 0) + v

    def parse(s):
        return date(int(s[0:4]), int(s[5:7]), int(s[8:10]))

    cur = parse(data["first_day"])
    last = parse(data["last_day"])
    out = []
    one = timedelta(days=1)
    while cur <= last:
        out.append([cur.strftime("%Y-%m-%d") if cur.year >= 1000 else
                    "%04d-%02d-%02d" % (cur.year, cur.month, cur.day),
                    totals.get(cur, 0)])
        cur += one
    return out
