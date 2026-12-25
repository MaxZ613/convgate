def solve(data):
    from datetime import datetime, timedelta
    
    events = data["events"]
    first_day = data["first_day"]
    last_day = data["last_day"]
    
    # Parse the date range
    first_date = datetime.strptime(first_day, "%Y-%m-%d").date()
    last_date = datetime.strptime(last_day, "%Y-%m-%d").date()
    
    # Dictionary to store totals per UTC day
    totals = {}
    
    # Initialize all days in range with 0
    current_date = first_date
    while current_date <= last_date:
        totals[current_date] = 0
        current_date += timedelta(days=1)
    
    # Process each event
    for event in events:
        at_str = event["at"]
        value = event["value"]
        
        # Parse the timestamp with timezone info
        # Format: YYYY-MM-DDTHH:MM:SS followed by Z or ±HH:MM
        if at_str.endswith("Z"):
            # UTC time
            dt = datetime.strptime(at_str[:-1], "%Y-%m-%dT%H:%M:%S")
            offset_hours = 0
            offset_minutes = 0
        else:
            # Has offset like +HH:MM or -HH:MM
            if "+" in at_str:
                dt_part, offset_part = at_str.rsplit("+", 1)
                offset_sign = 1
            else:
                dt_part, offset_part = at_str.rsplit("-", 1)
                offset_sign = -1
            
            dt = datetime.strptime(dt_part, "%Y-%m-%dT%H:%M:%S")
            offset_hours, offset_minutes = map(int, offset_part.split(":"))
            offset_hours *= offset_sign
            offset_minutes *= offset_sign
        
        # Convert local time to UTC
        # Local time = UTC + offset
        # UTC = Local time - offset
        offset = timedelta(hours=offset_hours, minutes=offset_minutes)
        utc_dt = dt - offset
        
        # Get the UTC date
        utc_date = utc_dt.date()
        
        # Add to totals if within range
        if first_date <= utc_date <= last_date:
            totals[utc_date] += value
    
    # Build result as list of [day, total] pairs in date order
    result = []
    current_date = first_date
    while current_date <= last_date:
        result.append([current_date.strftime("%Y-%m-%d"), totals[current_date]])
        current_date += timedelta(days=1)
    
    return result
