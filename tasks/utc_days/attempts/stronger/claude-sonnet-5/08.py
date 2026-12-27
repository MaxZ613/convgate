from datetime import datetime, timedelta, date, timezone

def solve(data):
    events = data["events"]
    first_day = date.fromisoformat(data["first_day"])
    last_day = date.fromisoformat(data["last_day"])

    totals = {}

    for ev in events:
        at = ev["at"]
        value = ev["value"]

        if at.endswith("Z"):
            offset_sign = 1
            offset_hours = 0
            offset_minutes = 0
            main = at[:-1]
        else:
            sign_char = at[-6]
            offset_sign = 1 if sign_char == '+' else -1
            offset_hours = int(at[-5:-3])
            offset_minutes = int(at[-2:])
            main = at[:-6]

        dt = datetime.strptime(main, "%Y-%m-%dT%H:%M:%S")
        offset = timedelta(hours=offset_hours, minutes=offset_minutes) * offset_sign
        dt_utc = dt - offset

        day = dt_utc.date()

        if first_day <= day <= last_day:
            totals[day] = totals.get(day, 0) + value

    result = []
    d = first_day
    while d <= last_day:
        result.append([d.isoformat(), totals.get(d, 0)])
        d += timedelta(days=1)

    return result
