from datetime import datetime, timedelta, timezone

def solve(data):
    events = data["events"]
    first_day = data["first_day"]
    last_day = data["last_day"]
    
    # Parse first_day and last_day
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
        
        # Parse the timestamp
        # Format: YYYY-MM-DDTHH:MM:SS followed by Z or ±HH:MM
        if at_str[-1] == 'Z':
            dt_part = at_str[:-1]
            offset_str = "+00:00"
        else:
            # Find the offset part (last 6 characters should be ±HH:MM)
            if at_str[-6] in ('+', '-'):
                dt_part = at_str[:-6]
                offset_str = at_str[-6:]
            else:
                # Shouldn't happen based on problem statement
                continue
        
        # Parse datetime part
        dt_naive = datetime.strptime(dt_part, "%Y-%m-%dT%H:%M:%S")
        
        # Parse offset
        sign = 1 if offset_str[0] == '+' else -1
        offset_hours = int(offset_str[1:3])
        offset_minutes = int(offset_str[4:6])
        offset_total_minutes = sign * (offset_hours * 60 + offset_minutes)
        offset = timezone(timedelta(minutes=offset_total_minutes))
        
        # Create timezone-aware datetime in local time
        dt_local = dt_naive.replace(tzinfo=offset)
        
        # Convert to UTC
        dt_utc = dt_local.astimezone(timezone.utc)
        
        # Get the UTC date
        utc_date = dt_utc.date()
        
        # Add value to the totals if the date is in range
        if utc_date in totals:
            totals[utc_date] += value
    
    # Build result
    result = []
    current_date = first_date
    while current_date <= last_date:
        result.append([current_date.strftime("%Y-%m-%d"), totals[current_date]])
        current_date += timedelta(days=1)
    
    return result
