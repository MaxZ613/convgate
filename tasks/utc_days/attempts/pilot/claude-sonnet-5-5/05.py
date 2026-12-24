from datetime import datetime, timedelta, date

def solve(data):
    events = data.get("events", []) or []
    first = date.fromisoformat(data["first_day"])
    last = date.fromisoformat(data["last_day"])
    totals = {}
    for e in events:
        at = e["at"]
        v = e["value"]
        dt = datetime(int(at[0:4]), int(at[5:7]), int(at[8:10]),
                      int(at[11:13]), int(at[14:16]), int(at[17:19]))
        rest = at[19:]
        if rest and rest[0] in "+-":
            sign = 1 if rest[0] == "+" else -1
            hh = int(rest[1:3])
            mm = int(rest[4:6])
            off = timedelta(hours=hh, minutes=mm) * sign
        else:
            off = timedelta(0)
        utc = dt - off
        d = utc.date()
        totals[d] = totals.get(d, 0) + v
    result = []
    d = first
    one = timedelta(days=1)
    while d <= last:
        result.append([d.isoformat(), totals.get(d, 0)])
        d += one
    return result
