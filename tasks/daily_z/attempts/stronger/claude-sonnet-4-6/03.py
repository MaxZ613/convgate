def solve(data):
    import math
    from datetime import datetime, timedelta, date
    
    events = data["events"]
    first_day = date.fromisoformat(data["first_day"])
    last_day = date.fromisoformat(data["last_day"])
    lookback = data["lookback"]
    
    day_totals = {}
    
    for event in events:
        at = event["at"]
        value = event["value"]
        
        if at.endswith('Z'):
            local_str = at[:-1]
            offset_minutes = 0
        else:
            sign_pos = None
            for i in range(len(at)-1, 10, -1):
                if at[i] in ('+', '-'):
                    sign_pos = i
                    break
            local_str = at[:sign_pos]
            offset_str = at[sign_pos:]
            sign = 1 if offset_str[0] == '+' else -1
            oh, om = int(offset_str[1:3]), int(offset_str[4:6])
            offset_minutes = sign * (oh * 60 + om)
        
        local_dt = datetime.strptime(local_str, "%Y-%m-%dT%H:%M:%S")
        utc_dt = local_dt - timedelta(minutes=offset_minutes)
        utc_date = utc_dt.date()
        
        day_totals[utc_date] = day_totals.get(utc_date, 0) + value
    
    result = []
    current = first_day
    one_day = timedelta(days=1)
    
    while current <= last_day:
        if current not in day_totals:
            result.append(None)
        else:
            total = day_totals[current]
            baseline = []
            for i in range(1, lookback + 1):
                prev_day = current - timedelta(days=i)
                if prev_day in day_totals:
                    baseline.append(day_totals[prev_day])
            
            if len(baseline) < 2:
                result.append(None)
            else:
                n = len(baseline)
                mean = sum(baseline) / n
                variance = sum((x - mean) ** 2 for x in baseline) / (n - 1)
                if variance == 0:
                    result.append(None)
                else:
                    result.append((total - mean) / math.sqrt(variance))
        
        current += one_day
    
    return result
