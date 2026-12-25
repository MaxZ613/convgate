from datetime import datetime, timedelta, timezone

def solve(data):
    events = data["events"]
    first_day = data["first_day"]
    last_day = data["last_day"]
    
    # Parse first and last day as UTC dates
    first_date = datetime.strptime(first_day, "%Y-%m-%d").date()
    last_date = datetime.strptime(last_day, "%Y-%m-%d").date()
    
    # Initialize totals for each day
    totals = {}
    current_date = first_date
    while current_date <= last_date:
        totals[current_date] = 0
        current_date += timedelta(days=1)
    
    # Process each event
    for event in events:
        at_str = event["at"]
        value = event["value"]
        
        # Parse the datetime string with timezone
        # Format: YYYY-MM-DDTHH:MM:SS followed by Z or ±HH:MM
        if at_str.endswith("Z"):
            dt = datetime.strptime(at_str[:-1], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
        else:
            # Has an offset like +HH:MM or -HH:MM
            dt_part = at_str[:-6]  # Everything except the offset
            offset_part = at_str[-6:]  # The offset part
            
            # Parse offset
            sign = 1 if offset_part[0] == '+' else -1
            offset_hours, offset_minutes = offset_part[1:].split(":")
            offset = timezone(timedelta(hours=sign * int(offset_hours), minutes=sign * int(offset_minutes)))
            
            # Parse datetime
            dt = datetime.strptime(dt_part, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=offset)
        
        # Convert to UTC
        utc_dt = dt.astimezone(timezone.utc)
        utc_date = utc_dt.date()
        
        # Add to totals if within range
        if first_date <= utc_date <= last_date:
            totals[utc_date] += value
    
    # Build result
    result = []
    current_date = first_date
    while current_date <= last_date:
        result.append([current_date.strftime("%Y-%m-%d"), totals[current_date]])
        current_date += timedelta(days=1)
    
    return result
