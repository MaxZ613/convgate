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
        s = ev["at"]
        v = ev["value"]
        if isinstance(v, float):
            v = int(v)
        local = datetime(
            int(s[0:4]), int(s[5:7]), int(s[8:10]),
            int(s[11:13]), int(s[14:16]), int(s[17:19]),
        )
        suffix = s[19:]
        if suffix in ("Z", "z") or suffix == "":
            off = timedelta(0)
        else:
            sign = -1 if suffix[0] == "-" else 1
            hh = int(suffix[1:3])
            mm = int(suffix[4:6])
            off = sign * timedelta(hours=hh, minutes=mm)
        utc = local - off
        ud = utc.date()
        if ud in totals:
            totals[ud] += v

    result = []
    d = first
    while d <= last:
        result.append([d.isoformat(), totals[d]])
        d += one
    return result
