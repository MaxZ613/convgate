from datetime import datetime, timedelta, timezone

def solve(data):
    events = data["events"]
    first_day = data["first_day"]
    last_day = data["last_day"]
    
    # Parse first and last day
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
        
        # Parse the timestamp with timezone
        # Format: YYYY-MM-DDTHH:MM:SS followed by Z or ±HH:MM
        if at_str.endswith("Z"):
            dt = datetime.strptime(at_str[:-1], "%Y-%m-%dT%H:%M:%S")
            tz_offset = timezone.utc
        else:
            # Find the last occurrence of + or - for timezone
            # It should be near the end after the time part
            if "+" in at_str:
                last_plus = at_str.rfind("+")
                dt_part = at_str[:last_plus]
                tz_part = at_str[last_plus:]
                dt = datetime.strptime(dt_part, "%Y-%m-%dT%H:%M:%S")
                sign = 1
                tz_str = tz_part[1:]
            else:
                last_minus = at_str.rfind("-")
                # Need to be careful: date has -, so find the - after the T
                t_index = at_str.index("T")
                last_minus = at_str.rfind("-")
                if last_minus <= t_index:
                    # No timezone offset, shouldn't happen based on problem
                    dt = datetime.strptime(at_str, "%Y-%m-%dT%H:%M:%S")
                    tz_offset = timezone.utc
                else:
                    dt_part = at_str[:last_minus]
                    tz_part = at_str[last_minus:]
                    dt = datetime.strptime(dt_part, "%Y-%m-%dT%H:%M:%S")
                    sign = -1
                    tz_str = tz_part[1:]
            
            if at_str.endswith("Z") == False and ("+") in at_str or ("-" in at_str and at_str.rfind("-") > at_str.index("T")):
                # Parse offset
                tz_parts = tz_str.split(":")
                hours = int(tz_parts[0])
                minutes = int(tz_parts[1]) if len(tz_parts) > 1 else 0
                offset_seconds = sign * (hours * 3600 + minutes * 60)
                tz_offset = timezone(timedelta(seconds=offset_seconds))
            else:
                tz_offset = timezone.utc
        
        # Create aware datetime with the parsed timezone
        aware_dt = dt.replace(tzinfo=tz_offset)
        
        # Convert to UTC
        utc_dt = aware_dt.astimezone(timezone.utc)
        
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
