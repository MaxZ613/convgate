from datetime import datetime, timedelta, timezone

def solve(data):
    events = data["events"]
    first_day = data["first_day"]
    last_day = data["last_day"]
    
    # Parse first_day and last_day
    first_date = datetime.strptime(first_day, "%Y-%m-%d").date()
    last_date = datetime.strptime(last_day, "%Y-%m-%d").date()
    
    # Initialize totals dictionary for all days in range
    totals = {}
    current_date = first_date
    while current_date <= last_date:
        totals[current_date] = 0
        current_date += timedelta(days=1)
    
    # Process each event
    for event in events:
        at_str = event["at"]
        value = event["value"]
        
        # Parse the timestamp
        # Format: YYYY-MM-DDTHH:MM:SS followed by Z or ±HH:MM
        if at_str[-1] == 'Z':
            # UTC timezone
            dt = datetime.strptime(at_str[:-1], "%Y-%m-%dT%H:%M:%S")
            tz_offset = timezone.utc
        else:
            # Has an offset
            if '+' in at_str[-6:]:
                # Positive offset
                dt_part, offset_part = at_str.rsplit('+', 1)
                dt = datetime.strptime(dt_part, "%Y-%m-%dT%H:%M:%S")
                offset_hours, offset_minutes = map(int, offset_part.split(':'))
                tz_offset = timezone(timedelta(hours=offset_hours, minutes=offset_minutes))
            else:
                # Negative offset
                dt_part, offset_part = at_str.rsplit('-', 1)
                dt = datetime.strptime(dt_part, "%Y-%m-%dT%H:%M:%S")
                offset_hours, offset_minutes = map(int, offset_part.split(':'))
                tz_offset = timezone(timedelta(hours=-offset_hours, minutes=-offset_minutes))
        
        # Create aware datetime with the local timezone
        local_dt = dt.replace(tzinfo=tz_offset)
        
        # Convert to UTC
        utc_dt = local_dt.astimezone(timezone.utc)
        
        # Get the UTC date
        utc_date = utc_dt.date()
        
        # Add to totals if within range
        if first_date <= utc_date <= last_date:
            totals[utc_date] += value
    
    # Build result
    result = []
    current_date = first_date
    while current_date <= last_date:
        result.append([current_date.isoformat(), totals[current_date]])
        current_date += timedelta(days=1)
    
    return result
