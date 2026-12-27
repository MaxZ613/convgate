def solve(data):
    import datetime
    import math
    
    events = data["events"]
    first_day = datetime.date.fromisoformat(data["first_day"])
    last_day = datetime.date.fromisoformat(data["last_day"])
    lookback = data["lookback"]
    
    day_totals = {}
    
    for event in events:
        at = event["at"]
        value = event["value"]
        
        t_idx = at.index('T')
        date_part = at[:t_idx]
        time_and_offset = at[t_idx+1:]
        
        time_part = time_and_offset[:8]
        offset_part = time_and_offset[8:]
        
        year, month, day = int(date_part[:4]), int(date_part[5:7]), int(date_part[8:10])
        hour, minute, second = int(time_part[:2]), int(time_part[3:5]), int(time_part[6:8])
        
        if offset_part == 'Z':
            offset_minutes = 0
        else:
            sign = 1 if offset_part[0] == '+' else -1
            oh = int(offset_part[1:3])
            om = int(offset_part[4:6])
            offset_minutes = sign * (oh * 60 + om)
        
        local_dt = datetime.datetime(year, month, day, hour, minute, second)
        utc_dt = local_dt - datetime.timedelta(minutes=offset_minutes)
        utc_date = utc_dt.date()
        
        day_totals[utc_date] = day_totals.get(utc_date, 0) + value
    
    result = []
    current = first_day
    one_day = datetime.timedelta(days=1)
    
    while current <= last_day:
        if current not in day_totals:
            result.append(None)
            current += one_day
            continue
        
        total_d = day_totals[current]
        
        baseline = []
        for i in range(1, lookback + 1):
            prev_day = current - datetime.timedelta(days=i)
            if prev_day in day_totals:
                baseline.append(day_totals[prev_day])
        
        if len(baseline) < 2:
            result.append(None)
            current += one_day
            continue
        
        n = len(baseline)
        mean = sum(baseline) / n
        variance = sum((x - mean) ** 2 for x in baseline) / (n - 1)
        
        if variance == 0:
            result.append(None)
            current += one_day
            continue
        
        std = math.sqrt(variance)
        score = (total_d - mean) / std
        result.append(score)
        
        current += one_day
    
    return result
