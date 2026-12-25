from datetime import datetime, timedelta, date

def solve(data):
    totals = {}
    for ev in data.get("events", []):
        at = ev["at"]
        v = int(ev["value"])
        local = datetime(
            int(at[0:4]), int(at[5:7]), int(at[8:10]),
            int(at[11:13]), int(at[14:16]), int(at[17:19]),
        )
        suffix = at[19:]
        if suffix and suffix[0] in "+-":
            sign = 1 if suffix[0] == "+" else -1
            hh = int(suffix[1:3])
            mm = int(suffix[4:6])
            off = timedelta(hours=hh, minutes=mm) * sign
        else:
            off = timedelta(0)
        utc = local - off
        d = utc.date()
        totals[d] = totals.get(d, 0) + v

    fd = data["first_day"]
    ld = data["last_day"]
    cur = date(int(fd[0:4]), int(fd[5:7]), int(fd[8:10]))
    end = date(int(ld[0:4]), int(ld[5:7]), int(ld[8:10]))
    out = []
    one = timedelta(days=1)
    while cur <= end:
        out.append([cur.isoformat(), totals.get(cur, 0)])
        cur += one
    return out
