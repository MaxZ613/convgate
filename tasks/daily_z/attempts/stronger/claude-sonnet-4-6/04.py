def solve(data):
    from datetime import datetime, timedelta, date
    import math
    
    events = data["events"]
    first_day = date.fromisoformat(data["first_day"])
    last_day = date.fromisoformat(data["last_day"])
    lookback = data["lookback"]
    
    def parse_event(ev):
        at = ev["at"]
        value = ev["value"]
        if at.endswith('Z'):
            dt_str = at[:-1]
            offset_minutes = 0
        else:
            sign_pos = 19
            sign = at[sign_pos]
            dt_str = at[:sign_pos]
            offset_part = at[sign_pos+1:]
            oh, om = offset_part.split(':')
            offset_minutes = int(oh) * 60 + int(om)
            if sign == '-':
                offset_minutes = -offset_minutes
        
        dt_local = datetime.fromisoformat(dt_str)
        dt_utc = dt_local - timedelta(minutes=offset_minutes)
        return dt_utc.date(), value
    
    day_totals = {}
    for ev in events:
        utc_date, value = parse_event(ev)
        day_totals[utc_date] = day_totals.get(utc_date, 0) + value
    
    result = []
    num_days = (last_day - first_day).days + 1
    
    for i in range(num_days):
        d = first_day + timedelta(days=i)
        
        if d not in day_totals:
            result.append(None)
            continue
        
        total_d = day_totals[d]
        
        baseline = []
        for j in range(1, lookback + 1):
            prev_day = d - timedelta(days=j)
            if prev_day in day_totals:
                baseline.append(day_totals[prev_day])
        
        if len(baseline) < 2:
            result.append(None)
            continue
        
        n = len(baseline)
        mean_b = sum(baseline) / n
        variance = sum((x - mean_b) ** 2 for x in baseline) / (n - 1)
        
        if variance == 0:
            result.append(None)
            continue
        
        std_b = math.sqrt(variance)
        result.append((total_d - mean_b) / std_b)
    
    return result
