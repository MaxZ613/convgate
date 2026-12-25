def solve(data):
    from datetime import datetime, timedelta
    
    events = data["events"]
    first_day = data["first_day"]
    last_day = data["last_day"]
    
    # Parse first_day and last_day
    first_date = datetime.strptime(first_day, "%Y-%m-%d").date()
    last_date = datetime.strptime(last_day, "%Y-%m-%d").date()
    
    # Dictionary to store totals per UTC day
    totals = {}
    
    # Process each event
    for event in events:
        at = event["at"]
        value = event["value"]
        
        # Parse the timestamp with offset
        # Format: YYYY-MM-DDTHH:MM:SS followed by Z or ±HH:MM
        
        # Split datetime and offset
        if at[-1] == 'Z':
            dt_part = at[:-1]
            offset_str = "+00:00"
        else:
            # Find the last + or - which indicates the offset
            for i in range(len(at) - 1, -1, -1):
                if at[i] in ('+', '-'):
                    dt_part = at[:i]
                    offset_str = at[i:]
                    break
        
        # Parse datetime
        local_dt = datetime.strptime(dt_part, "%Y-%m-%dT%H:%M:%S")
        
        # Parse offset
        sign = 1 if offset_str[0] == '+' else -1
        offset_parts = offset_str[1:].split(':')
        offset_hours = int(offset_parts[0])
        offset_minutes = int(offset_parts[1])
        offset = timedelta(hours=sign * offset_hours, minutes=sign * offset_minutes)
        
        # Convert to UTC
        utc_dt = local_dt - offset
        utc_date = utc_dt.date()
        
        # Only include if within the range
        if first_date <= utc_date <= last_date:
            date_str = utc_date.isoformat()
            totals[date_str] = totals.get(date_str, 0) + value
    
    # Generate output for all days in range
    result = []
    current_date = first_date
    while current_date <= last_date:
        date_str = current_date.isoformat()
        total = totals.get(date_str, 0)
        result.append([date_str, total])
        current_date += timedelta(days=1)
    
    return result
