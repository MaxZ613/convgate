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
            local_str = at[:-1]
        else:
            # find the offset part: last occurrence of + or - after position 10 (date part)
            sign_char = None
            sign_pos = -1
            for i in range(len(at) - 1, -1, -1):
                if at[i] == '+' or at[i] == '-':
                    sign_char = at[i]
                    sign_pos = i
                    break
            local_str = at[:sign_pos]
            offset_str = at[sign_pos+1:]
            oh, om = offset_str.split(":")
            offset_h = int(oh)
            offset_m = int(om)
            offset_sign = 1 if sign_char == '+' else -1

        local_dt = datetime.fromisoformat(local_str)
        offset_minutes = offset_sign * (offset_h * 60 + offset_m)
        utc_dt = local_dt - timedelta(minutes=offset_minutes)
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
                dd = cur - timedelta(days=i)
                if dd in day_totals:
                    baseline.append(day_totals[dd])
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
        cur += timedelta(days=1)

    return result
