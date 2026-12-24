from datetime import date, datetime, timedelta


def solve(data):
    first = date.fromisoformat(data["first_day"])
    last = date.fromisoformat(data["last_day"])

    # Initialise every day in the range to 0.
    totals = {}
    d = first
    while d <= last:
        totals[d] = 0
        d += timedelta(days=1)

    for ev in data.get("events", []):
        s = ev["at"]
        value = int(ev["value"])

        if s[-1] in "Zz":
            base = s[:-1]
            offset_minutes = 0
        else:
            sign_char = s[-6]
            hh = int(s[-5:-3])
            mm = int(s[-2:])
            sign = -1 if sign_char == "-" else 1
            offset_minutes = sign * (hh * 60 + mm)
            base = s[:-6]

        local = datetime.strptime(base, "%Y-%m-%dT%H:%M:%S")
        # local = UTC + offset, so UTC = local - offset
        utc = local - timedelta(minutes=offset_minutes)
        day = utc.date()

        if day in totals:
            totals[day] += value

    result = []
    d = first
    while d <= last:
        result.append([d.isoformat(), totals[d]])
        d += timedelta(days=1)
    return result
