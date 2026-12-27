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
            offset_h = 0
            offset_m = 0
            dt_str = at[:-1]
        else:
            sign_char = at[-6]
            offset_h = int(at[-5:-3])
            offset_m = int(at[-2:])
            offset_sign = 1 if sign_char == "+" else -1
            dt_str = at[:-6]

        y = int(dt_str[0:4])
        mo = int(dt_str[5:7])
        d = int(dt_str[8:10])
        h = int(dt_str[11:13])
        mi = int(dt_str[14:16])
        se = int(dt_str[17:19])

        local_dt = datetime(y, mo, d, h, mi, se)
        offset = timedelta(hours=offset_h, minutes=offset_m) * offset_sign
        utc_dt = local_dt - offset
        utc_dt = utc_dt.replace(tzinfo=timezone.utc)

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
