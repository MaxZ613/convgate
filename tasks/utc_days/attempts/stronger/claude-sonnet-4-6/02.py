def solve(data):
    from datetime import datetime, timezone, timedelta, date
    
    events = data["events"]
    first_day = date.fromisoformat(data["first_day"])
    last_day = date.fromisoformat(data["last_day"])
    
    # Build a dict of totals per UTC day
    totals = {}
    
    # Initialize all days in range to 0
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
            # The offset is the last 6 characters
            offset_str = at_str[-6:]
            dt_str = at_str[:-6]
            sign = 1 if offset_str[0] == '+' else -1
            oh = int(offset_str[1:3])
            om = int(offset_str[4:6])
            offset_delta = timedelta(hours=oh, minutes=om) * sign
            tz = timezone(offset_delta)
            dt = datetime.fromisoformat(dt_str).replace(tzinfo=tz)
        
        # Convert to UTC
        dt_utc = dt.astimezone(timezone.utc)
        event_date = dt_utc.date()
        
        if event_date in totals:
            totals[event_date] += value
    
    # Build output list
    result = []
    current = first_day
    while current <= last_day:
        result.append([current.isoformat(), totals[current]])
        current += timedelta(days=1)
    
    return result
