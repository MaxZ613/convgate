import json
from datetime import datetime, timedelta
from statistics import mean, stdev

def solve(data):
    events = data["events"]
    first_day = data["first_day"]
    last_day = data["last_day"]
    lookback = data["lookback"]
    
    # Parse dates
    first_date = datetime.strptime(first_day, "%Y-%m-%d").date()
    last_date = datetime.strptime(last_day, "%Y-%m-%d").date()
    
    # Convert events to UTC and group by date
    daily_totals = {}  # date -> total
    
    for event in events:
        at_str = event["at"]
        value = event["value"]
        
        # Parse the datetime with offset
        # Format: YYYY-MM-DDTHH:MM:SS followed by Z, +HH:MM, or -HH:MM
        if at_str.endswith('Z'):
            dt_part = at_str[:-1]
            offset_hours, offset_minutes = 0, 0
        else:
            # Find the last + or -
            for i in range(len(at_str) - 1, -1, -1):
                if at_str[i] in ('+', '-'):
                    dt_part = at_str[:i]
                    offset_str = at_str[i:]
                    sign = 1 if offset_str[0] == '+' else -1
                    offset_parts = offset_str[1:].split(':')
                    offset_hours = sign * int(offset_parts[0])
                    offset_minutes = sign * int(offset_parts[1])
                    break
        
        # Parse local time
        local_dt = datetime.strptime(dt_part, "%Y-%m-%dT%H:%M:%S")
        
        # Convert to UTC by subtracting the offset
        utc_dt = local_dt - timedelta(hours=offset_hours, minutes=offset_minutes)
        utc_date = utc_dt.date()
        
        # Add to daily totals
        if utc_date not in daily_totals:
            daily_totals[utc_date] = 0
        daily_totals[utc_date] += value
    
    # Generate result for each day
    result = []
    current_date = first_date
    
    while current_date <= last_date:
        if current_date not in daily_totals:
            # No events on this day
            result.append(None)
        else:
            # Get baseline: lookback days before current_date with events
            baseline = []
            check_date = current_date - timedelta(days=1)
            days_checked = 0
            
            while days_checked < lookback:
                if check_date in daily_totals:
                    baseline.append(daily_totals[check_date])
                check_date -= timedelta(days=1)
                days_checked += 1
            
            # Reverse to get chronological order (not strictly necessary for calculation)
            baseline.reverse()
            
            # Check if we have enough data
            if len(baseline) < 2:
                result.append(None)
            else:
                # Calculate mean and stdev
                baseline_mean = mean(baseline)
                baseline_stdev = stdev(baseline)
                
                # Check if stdev is 0
                if baseline_stdev == 0:
                    result.append(None)
                else:
                    # Calculate z-score
                    day_total = daily_totals[current_date]
                    z_score = (day_total - baseline_mean) / baseline_stdev
                    result.append(z_score)
        
        current_date += timedelta(days=1)
    
    return result
