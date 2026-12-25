from datetime import datetime, timedelta, timezone

def solve(data):
    events = data["events"]
    first_day = data["first_day"]
    last_day = data["last_day"]
    
    # Parse first_day and last_day
    first_date = datetime.strptime(first_day, "%Y-%m-%d").date()
    last_date = datetime.strptime(last_day, "%Y-%m-%d").date()
    
    # Initialize totals for all days in range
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
        if at_str.endswith("Z"):
            dt_str = at_str[:-1]
            offset_str = "+00:00"
        else:
            # Find the last + or - which indicates the offset
            for i in range(len(at_str) - 1, -1, -1):
                if at_str[i] in ('+', '-'):
                    dt_str = at_str[:i]
                    offset_str = at_str[i:]
                    break
        
        # Parse local datetime
        local_dt = datetime.strptime(dt_str, "%Y-%m-%dT%H:%M:%S")
        
        # Parse offset
        sign = 1 if offset_str[0] == '+' else -1
        offset_parts = offset_str[1:].split(":")
        offset_hours = int(offset_parts[0])
        offset_minutes = int(offset_parts[1])
        offset = timezone(timedelta(hours=sign * offset_hours, minutes=sign * offset_minutes))
        
        # Create timezone-aware datetime in local time
        local_dt_aware = local_dt.replace(tzinfo=offset)
        
        # Convert to UTC
        utc_dt = local_dt_aware.astimezone(timezone.utc)
        
        # Get the UTC date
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
