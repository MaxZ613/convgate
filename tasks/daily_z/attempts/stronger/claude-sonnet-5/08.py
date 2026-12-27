from datetime import datetime, timedelta, timezone

def solve(data):
    events = data["events"]
    first_day = data["first_day"]
    last_day = data["last_day"]
    lookback = data["lookback"]

    daily_totals = {}

    for ev in events:
        at = ev["at"]
        value = ev["value"]
        # parse at
        if at.endswith("Z"):
            dt_str = at[:-1]
            offset_min = 0
        else:
            # +HH:MM or -HH:MM at the end
            sign = at[-6]
            hh = int(at[-5:-3])
            mm = int(at[-2:])
            offset_min = (hh * 60 + mm) * (1 if sign == '+' else -1)
            dt_str = at[:-6]

        naive = datetime.strptime(dt_str, "%Y-%m-%dT%H:%M:%S")
        utc_dt = naive - timedelta(minutes=offset_min)
        day = utc_dt.date()

        daily_totals[day] = daily_totals.get(day, 0) + value

    fd = datetime.strptime(first_day, "%Y-%m-%d").date()
    ld = datetime.strptime(last_day, "%Y-%m-%d").date()

    result = []
    d = fd
    while d <= ld:
        if d not in daily_totals:
            result.append(None)
            d += timedelta(days=1)
            continue

        total = daily_totals[d]

        baseline = []
        cur = d - timedelta(days=1)
        for _ in range(lookback):
            if cur in daily_totals:
                baseline.append(daily_totals[cur])
            cur -= timedelta(days=1)

        n = len(baseline)
        if n < 2:
            result.append(None)
            d += timedelta(days=1)
            continue

        mean = sum(baseline) / n
        var = sum((x - mean) ** 2 for x in baseline) / (n - 1)
        if var == 0:
            result.append(None)
            d += timedelta(days=1)
            continue

        std = var ** 0.5
        result.append((total - mean) / std)

        d += timedelta(days=1)

    return result
