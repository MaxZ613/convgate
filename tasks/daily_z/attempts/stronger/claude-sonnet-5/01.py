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
            offset_sign = 1
            offset_h = 0
            offset_m = 0
            dt_str = at[:-1]
        else:
            # find the offset part, format: +HH:MM or -HH:MM at the end
            sign_char = at[-6]
            assert sign_char in "+-"
            offset_sign = 1 if sign_char == "+" else -1
            offset_h = int(at[-5:-3])
            offset_m = int(at[-2:])
            dt_str = at[:-6]

        local_dt = datetime.fromisoformat(dt_str)
        offset = timedelta(hours=offset_h, minutes=offset_m) * offset_sign
        utc_dt = local_dt - offset
        utc_day = utc_dt.date()

        day_totals[utc_day] = day_totals.get(utc_day, 0) + value

    result = []
    d = first_day
    while d <= last_day:
        if d not in day_totals:
            result.append(None)
        else:
            total = day_totals[d]
            baseline = []
            cur = d - timedelta(days=1)
            for _ in range(lookback):
                if cur in day_totals:
                    baseline.append(day_totals[cur])
                cur -= timedelta(days=1)

            n = len(baseline)
            if n < 2:
                result.append(None)
            else:
                mean = sum(baseline) / n
                var = sum((x - mean) ** 2 for x in baseline) / (n - 1)
                if var == 0:
                    result.append(None)
                else:
                    std = var ** 0.5
                    result.append((total - mean) / std)
        d += timedelta(days=1)

    return result
