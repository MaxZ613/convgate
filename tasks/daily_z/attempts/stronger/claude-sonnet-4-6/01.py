def solve(data):
    from datetime import datetime, timedelta, date
    import math
    
    events = data["events"]
    first_day = date.fromisoformat(data["first_day"])
    last_day = date.fromisoformat(data["last_day"])
    lookback = data["lookback"]
    
    daily_totals = {}
    
    for event in events:
        at = event["at"]
        value = event["value"]
        
        if at.endswith('Z'):
            dt_str = at[:-1]
            offset_seconds = 0
        else:
            t_pos = at.index('T')
            rest = at[t_pos+1:]
            plus_pos = rest.rfind('+')
            minus_pos = rest.rfind('-')
            sign_pos = max(plus_pos, minus_pos)
            sign = rest[sign_pos]
            offset_str = rest[sign_pos+1:]
            dt_str = at[:t_pos+1] + rest[:sign_pos]
            oh, om = offset_str.split(':')
            offset_seconds = (int(oh) * 60 + int(om)) * 60
            if sign == '-':
                offset_seconds = -offset_seconds
        
        local_dt = datetime.fromisoformat(dt_str)
        utc_dt = local_dt - timedelta(seconds=offset_seconds)
        utc_date = utc_dt.date()
        
        daily_totals[utc_date] = daily_totals.get(utc_date, 0) + value
    
    result = []
    num_days = (last_day - first_day).days + 1
    
    for i in range(num_days):
        d = first_day + timedelta(days=i)
        
        if d not in daily_totals:
            result.append(None)
            continue
        
        total_d = daily_totals[d]
        
        baseline = []
        for j in range(1, lookback + 1):
            prev_day = d - timedelta(days=j)
            if prev_day in daily_totals:
                baseline.append(daily_totals[prev_day])
        
        if len(baseline) < 2:
            result.append(None)
            continue
        
        n = len(baseline)
        mean_b = sum(baseline) / n
        variance = sum((x - mean_b) ** 2 for x in baseline) / (n - 1)
        std_b = math.sqrt(variance)
        
        if std_b == 0:
            result.append(None)
            continue
        
        result.append((total_d - mean_b) / std_b)
    
    return result
