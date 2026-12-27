from datetime import datetime, timedelta, timezone, date


def _parse_offset(s: str) -> timedelta:
    if s == "Z":
        return timedelta(0)
    sign = 1 if s[0] == "+" else -1
    hh = int(s[1:3])
    mm = int(s[4:6])
    return sign * timedelta(hours=hh, minutes=mm)


def _parse_at(at: str) -> datetime:
    # Split the local datetime from the offset.
    if at.endswith("Z"):
        local_part = at[:-1]
        offset_part = "Z"
    else:
        # offset is the last 6 characters: +HH:MM or -HH:MM
        local_part = at[:-6]
        offset_part = at[-6:]
    local = datetime.strptime(local_part, "%Y-%m-%dT%H:%M:%S")
    offset = _parse_offset(offset_part)
    # Convert local time to UTC.
    utc_naive = local - offset
    return utc_naive


def solve(data):
    events = data.get("events", [])
    first_day = date.fromisoformat(data["first_day"])
    last_day = date.fromisoformat(data["last_day"])

    totals = {}
    for ev in events:
        utc_dt = _parse_at(ev["at"])
        d = utc_dt.date()
        totals[d] = totals.get(d, 0) + int(ev["value"])

    result = []
    cur = first_day
    one = timedelta(days=1)
    while cur <= last_day:
        result.append([cur.isoformat(), totals.get(cur, 0)])
        cur = cur + one
    return result
