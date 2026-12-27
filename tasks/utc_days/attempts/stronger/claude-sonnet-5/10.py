from datetime import datetime, timedelta, timezone

def solve(data):
    events = data["events"]
    first_day = data["first_day"]
    last_day = data["last_day"]

    def parse_dt(s):
        if s.endswith("Z"):
            dt_str = s[:-1]
            offset = timedelta(0)
        else:
            sign = s[-6]
            hh = int(s[-5:-3])
            mm = int(s[-2:])
            offset = timedelta(hours=hh, minutes=mm)
            if sign == '-':
                offset = -offset
            dt_str = s[:-6]
        naive = datetime.strptime(dt_str, "%Y-%m-%dT%H:%M:%S")
        utc_dt = naive - offset
        return utc_dt

    fd = datetime.strptime(first_day, "%Y-%m-%d").date()
    ld = datetime.strptime(last_day, "%Y-%m-%d").date()

    totals = {}
    cur = fd
    while cur <= ld:
        totals[cur.isoformat()] = 0
        cur += timedelta(days=1)

    for ev in events:
        at = ev["at"]
        value = ev["value"]
        utc_dt = parse_dt(at)
        day = utc_dt.date()
        key = day.isoformat()
        if key in totals:
            totals[key] += value

    result = []
    cur = fd
    while cur <= ld:
        key = cur.isoformat()
        result.append([key, totals[key]])
        cur += timedelta(days=1)

    return result
