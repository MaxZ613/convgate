from datetime import datetime, date, timedelta, timezone


def _parse_offset(s):
    if s in ("Z", "z"):
        return timedelta(0)
    sign = 1
    if s[0] == "+":
        sign = 1
    elif s[0] == "-":
        sign = -1
    else:
        raise ValueError("bad offset")
    hh, mm = s[1:].split(":")
    return sign * timedelta(hours=int(hh), minutes=int(mm))


def _parse_at(at):
    # Split off the offset: last part after the time
    if at.endswith("Z") or at.endswith("z"):
        base, off = at[:-1], "Z"
    else:
        # offset is the last 6 characters: +HH:MM or -HH:MM
        base, off = at[:-6], at[-6:]
    local = datetime.strptime(base, "%Y-%m-%dT%H:%M:%S")
    offset = _parse_offset(off)
    utc = local - offset
    return utc.date()


def solve(data):
    first = date.fromisoformat(data["first_day"])
    last = date.fromisoformat(data["last_day"])

    totals = {}
    for ev in data.get("events", []):
        d = _parse_at(ev["at"])
        totals[d] = totals.get(d, 0) + int(ev["value"])

    result = []
    cur = first
    one = timedelta(days=1)
    while cur <= last:
        result.append([cur.isoformat(), int(totals.get(cur, 0))])
        cur += one
    return result
