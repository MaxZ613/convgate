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


def _parse_at_utc_date(at):
    # Split off the offset: last 'Z', or last '+'/'-' after the time part.
    if at.endswith("Z"):
        local_str = at[:-1]
        offset = timedelta(0)
    else:
        # the offset is the last 6 characters: [+-]HH:MM
        off_str = at[-6:]
        local_str = at[:-6]
        offset = _parse_offset(off_str)
    local_dt = datetime.strptime(local_str, "%Y-%m-%dT%H:%M:%S")
    utc_dt = local_dt - offset
    return utc_dt.date()


def solve(data):
    events = data.get("events", [])
    first = date.fromisoformat(data["first_day"])
    last = date.fromisoformat(data["last_day"])

    totals = {}
    for ev in events:
        d = _parse_at_utc_date(ev["at"])
        totals[d] = totals.get(d, 0) + int(ev["value"])

    result = []
    cur = first
    one = timedelta(days=1)
    while cur <= last:
        result.append([cur.isoformat(), int(totals.get(cur, 0))])
        cur += one
    return result
