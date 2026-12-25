from datetime import datetime, timedelta, date

def solve(data):
    events = data.get("events", []) or []
    first = date.fromisoformat(data["first_day"])
    last = date.fromisoformat(data["last_day"])

    totals = {}
    d = first
    one = timedelta(days=1)
    while d <= last:
        totals[d] = 0
        d += one

    for ev in events:
        at = ev["at"]
        v = ev["value"]
        if isinstance(v, float):
            v = int(v)
        base = datetime(
            int(at[0:4]), int(at[5:7]), int(at[8:10]),
            int(at[11:13]), int(at[14:16]), int(at[17:19]),
        )
        suf = at[19:]
        if suf in ("Z", "z"):
            off = 0
        else:
            sign = -1 if suf[0] == "-" else 1
            hh = int(suf[1:3])
            mm = int(suf[4:6])
            off = sign * (hh * 60 + mm)
        utc = base - timedelta(minutes=off)
        key = utc.date()
        if key in totals:
            totals[key] += v

    result = []
    d = first
    while d <= last:
        result.append([d.isoformat(), totals[d]])
        d += one
    return result
