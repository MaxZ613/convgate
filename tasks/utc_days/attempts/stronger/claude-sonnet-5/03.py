from datetime import datetime, timedelta, timezone

def solve(data):
    events = data["events"]
    first_day = data["first_day"]
    last_day = data["last_day"]

    def parse_date(s):
        y, m, d = map(int, s.split("-"))
        return datetime(y, m, d, tzinfo=timezone.utc)

    first_dt = parse_date(first_day)
    last_dt = parse_date(last_day)

    totals = {}
    cur = first_dt
    while cur <= last_dt:
        totals[cur.strftime("%Y-%m-%d")] = 0
        cur += timedelta(days=1)

    for event in events:
        at = event["at"]
        value = event["value"]

        if at.endswith("Z"):
            offset_sign = 1
            offset_hours = 0
            offset_minutes = 0
            main_part = at[:-1]
        else:
            sign_char = at[-6]
            offset_sign = 1 if sign_char == "+" else -1
            offset_hours = int(at[-5:-3])
            offset_minutes = int(at[-2:])
            main_part = at[:-6]

        year = int(main_part[0:4])
        month = int(main_part[5:7])
        day = int(main_part[8:10])
        hour = int(main_part[11:13])
        minute = int(main_part[14:16])
        second = int(main_part[17:19])

        local_dt = datetime(year, month, day, hour, minute, second, tzinfo=timezone.utc)
        offset = timedelta(hours=offset_hours, minutes=offset_minutes) * offset_sign
        utc_dt = local_dt - offset

        day_key = utc_dt.strftime("%Y-%m-%d")
        if day_key in totals:
            totals[day_key] += value

    result = []
    cur = first_dt
    while cur <= last_dt:
        key = cur.strftime("%Y-%m-%d")
        result.append([key, totals[key]])
        cur += timedelta(days=1)

    return result
