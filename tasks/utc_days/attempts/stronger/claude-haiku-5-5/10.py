from datetime import datetime, timedelta, timezone, date


def _parse_offset(s: str) -> timedelta:
    if s == "Z":
        return timedelta(0)
    sign = 1 if s[0] == "+" else -1
    hh = int(s[1:3])
    mm = int(s[4:6])
    return sign * timedelta(hours=hh, minutes=mm)


def _parse_at_utc_date(at: str) -> date:
    # Split off the offset: it is either 'Z' or the last 6 chars (+HH:MM / -HH:MM)
    if at.endswith("Z"):
        local_part = at[:-1]
        offset = timedelta(0)
    else:
        local_part = at[:-6]
        offset = _parse_offset(at[-6:])
    local_dt = datetime.strptime(local_part, "%Y-%m-%dT%H:%M:%S")
    utc_dt = local_dt - offset
    return utc_dt.date()


def solve(data):
    first_day = date.fromisoformat(data["first_day"])
    last_day = date.fromisoformat(data["last_day"])

    totals = {}
    d = first_day
    while d <= last_day:
        totals[d] = 0
        d += timedelta(days=1)

    for ev in data.get("events", []):
        utc_day = _parse_at_utc_date(ev["at"])
        if utc_day in totals:
            totals[utc_day] += int(ev["value"])

    result = []
    d = first_day
    while d <= last_day:
        result.append([d.isoformat(), totals[d]])
        d += timedelta(days=1)
    return result
