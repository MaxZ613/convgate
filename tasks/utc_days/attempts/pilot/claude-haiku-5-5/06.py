from datetime import datetime, timedelta, date


def _parse_offset(s):
    # s is "Z" or "+HH:MM" / "-HH:MM"
    if s == "Z":
        return timedelta(0)
    sign = -1 if s[0] == "-" else 1
    hh = int(s[1:3])
    mm = int(s[4:6])
    return sign * timedelta(hours=hh, minutes=mm)


def solve(data):
    events = data.get("events", [])
    first = datetime.strptime(data["first_day"], "%Y-%m-%d").date()
    last = datetime.strptime(data["last_day"], "%Y-%m-%d").date()

    totals = {}
    for ev in events:
        at = ev["at"]
        local = datetime.strptime(at[:19], "%Y-%m-%dT%H:%M:%S")
        offset = _parse_offset(at[19:])
        utc = local - offset
        d = utc.date()
        totals[d] = totals.get(d, 0) + int(ev["value"])

    result = []
    cur = first
    one = timedelta(days=1)
    while cur <= last:
        result.append([cur.isoformat(), int(totals.get(cur, 0))])
        cur = cur + one
    return result
