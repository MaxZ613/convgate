from datetime import datetime, timedelta, timezone, date

def solve(data):
    events = data["events"]
    first_day = datetime.strptime(data["first_day"], "%Y-%m-%d").date()
    last_day = datetime.strptime(data["last_day"], "%Y-%m-%d").date()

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
        tz = timezone(offset)
        aware = naive.replace(tzinfo=tz)
        utc_dt = aware.astimezone(timezone.utc)
        day = utc_dt.date()

        if first_day <= day <= last_day:
            totals[day] = totals.get(day, 0) + value

    result = []
    current = first_day
    while current <= last_day:
        result.append([current.strftime("%Y-%m-%d"), totals.get(current, 0)])
        current += timedelta(days=1)

    return result
