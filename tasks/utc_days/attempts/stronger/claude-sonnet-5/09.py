from datetime import datetime, timedelta, timezone, date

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
            dt_str = at[:-1]
        else:
            sign_char = at[-6]
            offset_sign = 1 if sign_char == '+' else -1
            offset_hours = int(at[-5:-3])
            offset_minutes = int(at[-2:])
            dt_str = at[:-6]

        naive = datetime.strptime(dt_str, "%Y-%m-%dT%H:%M:%S")
        offset = timedelta(hours=offset_hours, minutes=offset_minutes) * offset_sign
        utc_dt = naive - offset

        day = utc_dt.date()
        if first_day <= day <= last_day:
            totals[day] = totals.get(day, 0) + value

    result = []
    d = first_day
    while d <= last_day:
        result.append([d.isoformat(), totals.get(d, 0)])
        d += timedelta(days=1)

    return result
