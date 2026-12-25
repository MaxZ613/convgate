from datetime import datetime, timedelta, timezone

def solve(data):
    events = data["events"]
    first_day = data["first_day"]
    last_day = data["last_day"]
    
    # Parse first_day and last_day
    first_date = datetime.strptime(first_day, "%Y-%m-%d").date()
    last_date = datetime.strptime(last_day, "%Y-%m-%d").date()
    
    # Initialize totals for each day in the range
    totals = {}
    current_date = first_date
    while current_date <= last_date:
        totals[current_date] = 0
        current_date += timedelta(days=1)
    
    # Process each event
    for event in events:
        at_str = event["at"]
        value = event["value"]
        
        # Parse the datetime with timezone
        # Format: YYYY-MM-DDTHH:MM:SS followed by Z or ±HH:MM
        if at_str.endswith('Z'):
            # UTC timezone
            dt_str = at_str[:-1]
            dt = datetime.strptime(dt_str, "%Y-%m-%dT%H:%M:%S")
            tz_offset = timezone.utc
        else:
            # Has an offset like +HH:MM or -HH:MM
            if '+' in at_str:
                dt_str, offset_str = at_str.rsplit('+', 1)
                sign = 1
            else:
                dt_str, offset_str = at_str.rsplit('-', 1)
                sign = -1
            
            dt = datetime.strptime(dt_str, "%Y-%m-%dT%H:%M:%S")
            
            # Parse offset
            offset_parts = offset_str.split(':')
            hours = int(offset_parts[0])
            minutes = int(offset_parts[1])
            total_minutes = sign * (hours * 60 + minutes)
            tz_offset = timezone(timedelta(minutes=total_minutes))
        
        # Create timezone-aware datetime in local time
        dt_local = dt.replace(tzinfo=tz_offset)
        
        # Convert to UTC
        dt_utc = dt_local.astimezone(timezone.utc)
        
        # Get the UTC date
        utc_date = dt_utc.date()
        
        # Only count if within range
        if first_date <= utc_date <= last_date:
            totals[utc_date] += value
    
    # Build result as list of [day, total] pairs
    result = []
    current_date = first_date
    while current_date <= last_date:
        result.append([current_date.strftime("%Y-%m-%d"), totals[current_date]])
        current_date += timedelta(days=1)
    
    return result
