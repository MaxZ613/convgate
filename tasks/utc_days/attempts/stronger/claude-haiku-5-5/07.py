from datetime import datetime, timedelta, timezone, date


def _parse_offset(s):
    # s is "Z" or "+HH:MM" / "-HH:MM"
    if s == "Z":
        return timedelta(0)
    sign = 1
    if s[0] == "+":
        sign = 1
    elif s[0] == "-":
        sign = -1
    else:
        raise ValueError("bad offset")
    hh = int(s[1:3])
    mm = int(s[4:6])
    return sign * timedelta(hours=hh, minutes=mm)


def _parse_at(at):
    # Split off the offset: last char Z, or last 6 chars are +HH:MM / -HH:MM
    if at.endswith("Z"):
        base = at[:-1]
        off = timedelta(0)
    else:
        base = at[:-6]
        off = _parse_offset(at[-6:])
    local = datetime.strptime(base, "%Y-%m-%dT%H:%M:%S")
    utc_naive = local - off
    return utc_naive.date()


def solve(data):
    events = data.get("events", [])
    first = date.fromisoformat(data["first_day"])
    last = date.fromisoformat(data["last_day"])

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
