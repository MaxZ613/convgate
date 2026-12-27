from datetime import datetime, timedelta, date

def solve(data):
    events = data["events"]
    first_day = datetime.strptime(data["first_day"], "%Y-%m-%d").date()
    last_day = datetime.strptime(data["last_day"], "%Y-%m-%d").date()
    lookback = data["lookback"]

    day_totals = {}

    for ev in events:
        at = ev["at"]
        value = ev["value"]

        if at.endswith("Z"):
            offset_minutes = 0
            dt_str = at[:-1]
        else:
            sign = at[-6]
            hh = int(at[-5:-3])
            mm = int(at[-2:])
            offset_minutes = (hh * 60 + mm) * (1 if sign == '+' else -1)
            dt_str = at[:-6]

        local_dt = datetime.strptime(dt_str, "%Y-%m-%dT%H:%M:%S")
        utc_dt = local_dt - timedelta(minutes=offset_minutes)
        d = utc_dt.date()

        day_totals[d] = day_totals.get(d, 0) + value

    result = []
    cur = first_day
    while cur <= last_day:
        if cur not in day_totals:
            result.append(None)
        else:
            baseline = []
            check_day = cur - timedelta(days=1)
            count = 0
            while count < lookback:
                if check_day in day_totals:
                    baseline.append(day_totals[check_day])
                check_day -= timedelta(days=1)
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
