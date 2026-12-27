from datetime import datetime, timedelta, date
import statistics

def solve(data):
    events = data["events"]
    first_day = date.fromisoformat(data["first_day"])
    last_day = date.fromisoformat(data["last_day"])
    lookback = data["lookback"]

    day_totals = {}

    for ev in events:
        at = ev["at"]
        value = ev["value"]
        if at.endswith("Z"):
            offset_sign = 1
            offset_hours = 0
            offset_minutes = 0
            local_str = at[:-1]
        else:
            # find +HH:MM or -HH:MM at the end
            sign_char = at[-6]
            offset_str = at[-5:]
            local_str = at[:-6]
            offset_hours = int(offset_str[:2])
            offset_minutes = int(offset_str[3:5])
            offset_sign = 1 if sign_char == '+' else -1

        local_dt = datetime.fromisoformat(local_str)
        offset_delta = timedelta(hours=offset_hours, minutes=offset_minutes) * offset_sign
        utc_dt = local_dt - offset_delta

        d = utc_dt.date()
        day_totals[d] = day_totals.get(d, 0) + value

    result = []
    cur = first_day
    while cur <= last_day:
        if cur not in day_totals:
            result.append(None)
        else:
            total = day_totals[cur]
            baseline = []
            for i in range(1, lookback + 1):
                day = cur - timedelta(days=i)
                if day in day_totals:
                    baseline.append(day_totals[day])
            if len(baseline) < 2:
                result.append(None)
            else:
                mean = statistics.mean(baseline)
                std = statistics.stdev(baseline)
                if std == 0:
                    result.append(None)
                else:
                    result.append((total - mean) / std)
        cur += timedelta(days=1)

    return result
