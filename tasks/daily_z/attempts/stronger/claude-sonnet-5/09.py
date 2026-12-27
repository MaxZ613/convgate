from datetime import datetime, timedelta, date

def solve(data):
    events = data["events"]
    first_day = date.fromisoformat(data["first_day"])
    last_day = date.fromisoformat(data["last_day"])
    lookback = data["lookback"]

    day_totals = {}

    for ev in events:
        at = ev["at"]
        value = ev["value"]
        # parse at
        if at.endswith("Z"):
            offset = timedelta(0)
            dt_str = at[:-1]
        else:
            sign = at[-6]
            hh = int(at[-5:-3])
            mm = int(at[-2:])
            offset = timedelta(hours=hh, minutes=mm)
            if sign == '-':
                offset = -offset
            dt_str = at[:-6]
        local_dt = datetime.fromisoformat(dt_str)
        utc_dt = local_dt - offset
        d = utc_dt.date()
        day_totals[d] = day_totals.get(d, 0) + value

    result = []
    cur = first_day
    while cur <= last_day:
        if cur not in day_totals:
            result.append(None)
        else:
            # gather baseline: lookback calendar days before cur, only those with events
            baseline = []
            d = cur - timedelta(days=1)
            count = 0
            while count < lookback:
                if d in day_totals:
                    baseline.append(day_totals[d])
                d = d - timedelta(days=1)
                count += 1

            if len(baseline) < 2:
                result.append(None)
            else:
                n = len(baseline)
                mean = sum(baseline) / n
                var = sum((x - mean) ** 2 for x in baseline) / (n - 1)
                if var == 0:
                    result.append(None)
                else:
                    std = var ** 0.5
                    total = day_totals[cur]
                    result.append((total - mean) / std)
        cur += timedelta(days=1)

    return result
