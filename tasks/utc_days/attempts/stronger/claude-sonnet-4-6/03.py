def solve(data):
    from datetime import datetime, timezone, timedelta, date
    
    events = data["events"]
    first_day = date.fromisoformat(data["first_day"])
    last_day = date.fromisoformat(data["last_day"])
    
    # Build a dict of totals per UTC day
    totals = {}
    
    # Initialize all days in range with 0
    current = first_day
    while current <= last_day:
        totals[current] = 0
        current += timedelta(days=1)
    
    for event in events:
        at_str = event["at"]
        value = event["value"]
        
        # Parse the datetime string
        # Format: YYYY-MM-DDTHH:MM:SS followed by Z or +HH:MM or -HH:MM
        if at_str.endswith('Z'):
            dt_str = at_str[:-1]
            offset = timezone.utc
            dt = datetime.fromisoformat(dt_str).replace(tzinfo=offset)
        else:
            # Has offset +HH:MM or -HH:MM
            # The offset starts at position -6
            offset_str = at_str[-6:]  # e.g., +05:30 or -08:00
            dt_str = at_str[:-6]
            
            sign = 1 if offset_str[0] == '+' else -1
            oh = int(offset_str[1:3])
            om = int(offset_str[4:6])
            total_minutes = sign * (oh * 60 + om)
            tz = timezone(timedelta(minutes=total_minutes))
            dt = datetime.fromisoformat(dt_str).replace(tzinfo=tz)
        
        # Convert to UTC
        dt_utc = dt.astimezone(timezone.utc)
        utc_day = dt_utc.date()
        
        if utc_day in totals:
            totals[utc_day] += value
    
    # Build result list
    result = []
    current = first_day
    while current <= last_day:
        result.append([current.isoformat(), totals[current]])
        current += timedelta(days=1)
    
    return result
