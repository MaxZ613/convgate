from datetime import datetime, timedelta, date, timezone


def _parse_offset(s: str) -> timedelta:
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


def _parse_at(at: str) -> datetime:
    # Split the zone designator off the end of the string.
    if at.endswith("Z"):
        local_str = at[:-1]
        offset = timedelta(0)
    else:
        local_str = at[:-6]
        offset = _parse_offset(at[-6:])
    local = datetime.strptime(local_str, "%Y-%m-%dT%H:%M:%S")
    # UTC = local - offset
    return local - offset


def solve(data):
    first = date.fromisoformat(data["first_day"])
    last = date.fromisoformat(data["last_day"])

    # Build the output day list in order.
    days = []
    d = first
    while d <= last:
        days.append(d)
        d += timedelta(days=1)

    totals = {day: 0 for day in days}

    for ev in data.get("events", []):
        utc_dt = _parse_at(ev["at"])
        utc_day = utc_dt.date()
        if utc_day in totals:
            totals[utc_day] += int(ev["value"])

    return [[day.isoformat(), int(totals[day])] for day in days]
