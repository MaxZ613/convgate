from datetime import datetime, timedelta, timezone, date


def _parse_offset(s: str) -> timedelta:
    if s == "Z":
        return timedelta(0)
    sign = 1 if s[0] == "+" else -1
    hh = int(s[1:3])
    mm = int(s[4:6])
    return sign * timedelta(hours=hh, minutes=mm)


def _parse_at(at: str) -> datetime:
    # Split the offset suffix: either trailing 'Z' or last 6 chars +HH:MM / -HH:MM
    if at.endswith("Z"):
        local_str = at[:-1]
        off = timedelta(0)
    else:
        local_str = at[:-6]
        off = _parse_offset(at[-6:])
    local = datetime.strptime(local_str, "%Y-%m-%dT%H:%M:%S")
    # UTC = local - offset
    utc = local - off
    return utc


def solve(data):
    first = date.fromisoformat(data["first_day"])
    last = date.fromisoformat(data["last_day"])

    # Build the list of days in range, in order.
    days = []
    d = first
    while d <= last:
        days.append(d)
        d += timedelta(days=1)

    totals = {d: 0 for d in days}

    for ev in data.get("events", []):
        utc = _parse_at(ev["at"])
        day = utc.date()
        if day in totals:
            totals[day] += int(ev["value"])

    return [[d.isoformat(), int(totals[d])] for d in days]
