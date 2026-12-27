from datetime import datetime, timedelta, timezone


def solve(data):
    events = data["events"]
    first_day = data["first_day"]
    last_day = data["last_day"]

    def parse_day(s):
        return datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]))

    first_dt = parse_day(first_day)
    last_dt = parse_day(last_day)

    totals = {}
    day_cursor = first_dt
    while day_cursor <= last_dt:
        totals[day_cursor.strftime("%Y-%m-%d")] = 0
        day_cursor += timedelta(days=1)

    def parse_at(s):
        # s like YYYY-MM-DDTHH:MM:SS followed by Z or +HH:MM/-HH:MM
        date_part = s[0:10]
        time_part = s[11:19]
        rest = s[19:]
        year = int(date_part[0:4])
        month = int(date_part[5:7])
        day = int(date_part[8:10])
        hour = int(time_part[0:2])
        minute = int(time_part[3:5])
        second = int(time_part[6:8])

        if rest == "Z" or rest == "":
            offset_minutes = 0
        else:
            sign = 1 if rest[0] == '+' else -1
            oh = int(rest[1:3])
            om = int(rest[4:6])
            offset_minutes = sign * (oh * 60 + om)

        local_dt = datetime(year, month, day, hour, minute, second)
        utc_dt = local_dt - timedelta(minutes=offset_minutes)
        return utc_dt

    for event in events:
        at = event["at"]
        value = event["value"]
        utc_dt = parse_at(at)
        day_str = utc_dt.strftime("%Y-%m-%d")
        if day_str in totals:
            totals[day_str] += value

    result = []
    day_cursor = first_dt
    while day_cursor <= last_dt:
        day_str = day_cursor.strftime("%Y-%m-%d")
        result.append([day_str, totals[day_str]])
        day_cursor += timedelta(days=1)

    return result
