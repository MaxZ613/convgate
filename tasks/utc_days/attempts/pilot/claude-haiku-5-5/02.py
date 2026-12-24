from datetime import datetime, date, timedelta


def solve(data):
    totals = {}
    for ev in data.get("events", []):
        at = ev["at"]
        value = int(ev["value"])
        naive = datetime.fromisoformat(at[:19])
        suffix = at[19:]
        if suffix == "Z" or suffix == "":
            offset_min = 0
        else:
            sign = -1 if suffix[0] == "-" else 1
            hh = int(suffix[1:3])
            mm = int(suffix[4:6])
            offset_min = sign * (hh * 60 + mm)
        utc = naive - timedelta(minutes=offset_min)
        key = utc.date().isoformat()
        totals[key] = totals.get(key, 0) + value

    first = date.fromisoformat(data["first_day"])
    last = date.fromisoformat(data["last_day"])
    result = []
    d = first
    one = timedelta(days=1)
    while d <= last:
        key = d.isoformat()
        result.append([key, totals.get(key, 0)])
        d += one
    return result
