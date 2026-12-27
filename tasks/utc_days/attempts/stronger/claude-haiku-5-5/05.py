from datetime import datetime, timedelta, timezone, date


def _parse_offset(s: str) -> timezone:
    if s == "Z":
        return timezone.utc
    sign = 1 if s[0] == "+" else -1
    hh = int(s[1:3])
    mm = int(s[4:6])
    delta = timedelta(hours=hh, minutes=mm) * sign
    if delta == timedelta(0):
        return timezone.utc
    return timezone(delta)


def _parse_at(at: str) -> date:
    # Split the local datetime part from the offset part.
    if at.endswith("Z"):
        local_part, off = at[:-1], "Z"
    else:
        # Offset is the last 6 characters: +HH:MM or -HH:MM
        local_part, off = at[:-6], at[-6:]
    local_dt = datetime.strptime(local_part, "%Y-%m-%dT%H:%M:%S")
    tz = _parse_offset(off)
    aware = local_dt.replace(tzinfo=tz)
    return aware.astimezone(timezone.utc).date()


def solve(data):
    events = data.get("events", [])
    first = date.fromisoformat(data["first_day"])
    last = date.fromisoformat(data["last_day"])

    totals = {}
    for ev in events:
        day = _parse_at(ev["at"])
        totals[day] = totals.get(day, 0) + int(ev["value"])

    result = []
    d = first
    one = timedelta(days=1)
    while d <= last:
        result.append([d.isoformat(), int(totals.get(d, 0))])
        d += one
    return result
