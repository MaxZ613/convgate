from datetime import datetime, timedelta, timezone, date


def solve(data):
    events = data["events"]
    first_day = date.fromisoformat(data["first_day"])
    last_day = date.fromisoformat(data["last_day"])

    totals = {}
    d = first_day
    while d <= last_day:
        totals[d.isoformat()] = 0
        d += timedelta(days=1)

    for ev in events:
        at = ev["at"]
        value = ev["value"]

        if at.endswith("Z"):
            offset_sign = 1
            offset_h = 0
            offset_m = 0
            main = at[:-1]
        else:
            sign_char = at[-6]
            offset_sign = 1 if sign_char == "+" else -1
            offset_h = int(at[-5:-3])
            offset_m = int(at[-2:])
            main = at[:-6]

        naive = datetime.strptime(main, "%Y-%m-%dT%H:%M:%S")
        offset = timedelta(hours=offset_h, minutes=offset_m) * offset_sign
        utc_dt = naive - offset

        day_str = utc_dt.date().isoformat()
        if day_str in totals:
            totals[day_str] += value

    result = []
    d = first_day
    while d <= last_day:
        key = d.isoformat()
        result.append([key, totals[key]])
        d += timedelta(days=1)

    return result
