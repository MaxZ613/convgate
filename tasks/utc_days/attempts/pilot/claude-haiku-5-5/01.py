from datetime import datetime, timedelta, date


def solve(data):
    events = data.get("events", [])
    first_day = date.fromisoformat(data["first_day"])
    last_day = date.fromisoformat(data["last_day"])

    totals = {}
    for ev in events:
        at = ev["at"]
        value = int(ev["value"])

        # Local wall-clock time without the zone designator.
        naive = datetime.fromisoformat(at[:19])

        # Parse the zone designator: 'Z' or '+HH:MM' / '-HH:MM'.
        tz = at[19:].strip()
        if tz == "" or tz == "Z":
            offset_minutes = 0
        else:
            sign = -1 if tz[0] == "-" else 1
            hh = int(tz[1:3])
            mm = int(tz[4:6])
            offset_minutes = sign * (hh * 60 + mm)

        # Local = UTC + offset, so UTC = local - offset.
        utc = naive - timedelta(minutes=offset_minutes)
        key = utc.date().isoformat()
        totals[key] = totals.get(key, 0) + value

    result = []
    day = first_day
    one = timedelta(days=1)
    while day <= last_day:
        s = day.isoformat()
        result.append([s, int(totals.get(s, 0))])
        day += one
    return result
