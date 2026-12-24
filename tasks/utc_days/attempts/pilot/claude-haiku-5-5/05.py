from datetime import datetime, timedelta, date


def solve(data):
    events = data.get("events", [])
    first_day = data["first_day"]
    last_day = data["last_day"]

    first = date.fromisoformat(first_day)
    last = date.fromisoformat(last_day)

    totals = {}

    for ev in events:
        at = ev["at"]
        value = int(ev["value"])

        # Naive local date-time: "YYYY-MM-DDTHH:MM:SS"
        local = datetime(
            int(at[0:4]), int(at[5:7]), int(at[8:10]),
            int(at[11:13]), int(at[14:16]), int(at[17:19]),
        )

        suffix = at[19:]
        if suffix in ("Z", ""):
            offset_minutes = 0
        else:
            sign = -1 if suffix[0] == "-" else 1
            hh = int(suffix[1:3])
            mm = int(suffix[4:6])
            offset_minutes = sign * (hh * 60 + mm)

        utc = local - timedelta(minutes=offset_minutes)
        d = utc.date()

        if first <= d <= last:
            key = d.isoformat()
            totals[key] = totals.get(key, 0) + value

    result = []
    cur = first
    one = timedelta(days=1)
    while cur <= last:
        key = cur.isoformat()
        result.append([key, int(totals.get(key, 0))])
        cur += one

    return result
