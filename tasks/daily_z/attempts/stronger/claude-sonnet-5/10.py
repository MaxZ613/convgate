from datetime import datetime, timedelta, date, timezone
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
        # parse at
        if at.endswith("Z"):
            dt_str = at[:-1]
            offset = timedelta(0)
        else:
            sign = at[-6]
            hh = int(at[-5:-3])
            mm = int(at[-2:])
            offset = timedelta(hours=hh, minutes=mm)
            if sign == '-':
                offset = -offset
            dt_str = at[:-6]
        naive = datetime.fromisoformat(dt_str)
        utc_dt = naive - offset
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
            d = cur - timedelta(days=1)
            for _ in range(lookback):
                if d in day_totals:
                    baseline.append(day_totals[d])
                d -= timedelta(days=1)
            if len(baseline) < 2:
                result.append(None)
            else:
                mean = statistics.mean(baseline)
                stdev = statistics.stdev(baseline)
                if stdev == 0:
                    result.append(None)
                else:
                    result.append((total - mean) / stdev)
        cur += timedelta(days=1)

    return result
