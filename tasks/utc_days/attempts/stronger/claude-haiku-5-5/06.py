from datetime import datetime, timedelta, timezone, date


def _parse_offset(s: str) -> timezone:
    if s == "Z":
        return timezone.utc
    sign = 1 if s[0] == "+" else -1
    hh, mm = s[1:].split(":")
    delta = timedelta(hours=int(hh), minutes=int(mm)) * sign
    if delta == timedelta(0):
        return timezone.utc
    return timezone(delta)


def _to_utc_day(at: str) -> date:
    # Split off the offset: it is the trailing "Z", "+HH:MM" or "-HH:MM".
    if at.endswith("Z"):
        local_str, off = at[:-1], "Z"
    else:
        local_str, off = at[:-6], at[-6:]
    local = datetime.strptime(local_str, "%Y-%m-%dT%H:%M:%S")
    tz = _parse_offset(off)
    aware = local.replace(tzinfo=tz)
    return aware.astimezone(timezone.utc).date()


def solve(data):
    first = date.fromisoformat(data["first_day"])
    last = date.fromisoformat(data["last_day"])

    totals = {}
    d = first
    while d <= last:
        totals[d] = 0
        d += timedelta(days=1)

    for ev in data.get("events", []):
        day = _to_utc_day(ev["at"])
        if day in totals:
            totals[day] += int(ev["value"])

    result = []
    d = first
    while d <= last:
        result.append([d.isoformat(), totals[d]])
        d += timedelta(days=1)
    return result
