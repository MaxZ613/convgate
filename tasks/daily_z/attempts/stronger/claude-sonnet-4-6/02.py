def solve(data):
    from datetime import datetime, timezone, timedelta, date
    import math
    
    events = data["events"]
    first_day = date.fromisoformat(data["first_day"])
    last_day = date.fromisoformat(data["last_day"])
    lookback = data["lookback"]
    
    # Parse events and assign to UTC calendar days
    day_totals = {}  # date -> sum of values
    
    for event in events:
        at = event["at"]
        value = event["value"]
        
        # Parse the datetime with offset
        # Format: YYYY-MM-DDTHH:MM:SS then Z or +HH:MM or -HH:MM
        if at.endswith('Z'):
            dt_str = at[:-1]
            offset_minutes = 0
        else:
            # Find the offset part - last +/- that's part of offset
            # Offset is +HH:MM or -HH:MM at the end
            # The datetime part is 19 chars: YYYY-MM-DDTHH:MM:SS
            dt_str = at[:19]
            offset_str = at[19:]
            sign = 1 if offset_str[0] == '+' else -1
            oh, om = offset_str[1:].split(':')
            offset_minutes = sign * (int(oh) * 60 + int(om))
        
        # Parse local datetime
        # local time - offset = UTC
        # UTC = local - offset_minutes (in minutes)
        local_dt = datetime(
            int(dt_str[0:4]), int(dt_str[5:7]), int(dt_str[8:10]),
            int(dt_str[11:13]), int(dt_str[14:16]), int(dt_str[17:19])
        )
        
        # UTC = local - offset
        utc_dt = local_dt - timedelta(minutes=offset_minutes)
        utc_date = utc_dt.date()
        
        if utc_date not in day_totals:
            day_totals[utc_date] = 0
        day_totals[utc_date] += value
    
    # Generate result for each day in [first_day, last_day]
    result = []
    
    current = first_day
    one_day = timedelta(days=1)
    
    while current <= last_day:
        # Check if current day has events
        if current not in day_totals:
            result.append(None)
            current += one_day
            continue
        
        total_d = day_totals[current]
        
        # Collect baseline: lookback calendar days before current
        baseline = []
        for i in range(1, lookback + 1):
            prev_day = current - timedelta(days=i)
            if prev_day in day_totals:
                baseline.append(day_totals[prev_day])
        
        # Need at least 2 totals in baseline
        if len(baseline) < 2:
            result.append(None)
            current += one_day
            continue
        
        n = len(baseline)
        mean_b = sum(baseline) / n
        variance = sum((x - mean_b) ** 2 for x in baseline) / (n - 1)
        
        if variance == 0:
            result.append(None)
            current += one_day
            continue
        
        std_b = math.sqrt(variance)
        score = (total_d - mean_b) / std_b
        result.append(score)
        
        current += one_day
    
    return result
