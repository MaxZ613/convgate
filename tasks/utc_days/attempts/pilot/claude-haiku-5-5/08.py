from datetime import datetime, timedelta, date


def _parse_offset_minutes(suffix):
    s = suffix.strip()
    if s == "" or s in ("Z", "z"):
        return 0
    sign = 1
    if s[0] == "+":
        sign = 1
        s = s[1:]
    elif s[0] == "-":
        sign = -1
        s = s[1:]
    hh_s, mm_s = s.split(":")
    return sign * (int(hh_s) * 60 + int(mm_s))


def _utc_day(at):
    base = at[:19]
    suffix = at[19:]
    local = datetime.strptime(base, "%Y-%m-%dT%H:%M:%S")
    off = _parse_offset_minutes(suffix)
    utc = local - timedelta(minutes=off)
    return utc.date()


def solve(data):
    events = data.get("events", [])
    first = date.fromisoformat(data["first_day"])
    last = date.fromisoformat(data["last_day"])

    totals = {}
    d = first
    while d <= last:
        totals[d] = 0
        d += timedelta(days=1)

    for ev in events:
        day = _utc_day(ev["at"])
        if day in totals:
            totals[day] += int(ev["value"])

    result = []
    d = first
    while d <= last:
        result.append([d.isoformat(), int(totals[d])])
        d += timedelta(days=1)
    return result
