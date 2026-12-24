from datetime import datetime, timedelta, date


def _parse_at(s):
    s = s.strip()
    local = datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")
    rest = s[19:]
    if rest == "" or rest in ("Z", "z"):
        offset = timedelta(0)
    else:
        sign = -1 if rest[0] == "-" else 1
        hh = int(rest[1:3])
        mm = int(rest[4:6])
        offset = sign * timedelta(hours=hh, minutes=mm)
    utc = local - offset
    return utc.date()


def solve(data):
    events = data.get("events", []) or []
    first = datetime.strptime(data["first_day"], "%Y-%m-%d").date()
    last = datetime.strptime(data["last_day"], "%Y-%m-%d").date()

    totals = {}
    for ev in events:
        d = _parse_at(ev["at"])
        totals[d] = totals.get(d, 0) + int(ev["value"])

    result = []
    cur = first
    one = timedelta(days=1)
    while cur <= last:
        result.append([cur.isoformat(), int(totals.get(cur, 0))])
        cur += one
    return result
