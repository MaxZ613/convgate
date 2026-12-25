from datetime import datetime, timedelta
from statistics import mean, stdev
import json

def solve(data):
    events = data["events"]
    first_day = data["first_day"]
    last_day = data["last_day"]
    lookback = data["lookback"]
    
    # Parse dates
    first_date = datetime.strptime(first_day, "%Y-%m-%d").date()
    last_date = datetime.strptime(last_day, "%Y-%m-%d").date()
    
    # Convert events to UTC and group by calendar day (in UTC)
    day_totals = {}  # date -> total value
    
    for event in events:
        at_str = event["at"]
        value = event["value"]
        
        # Parse the datetime with offset
        # Format: YYYY-MM-DDTHH:MM:SS followed by Z, +HH:MM or -HH:MM
        if at_str[-1] == 'Z':
            local_time_str = at_str[:-1]
            offset_str = "Z"
        elif '+' in at_str[-6:] or '-' in at_str[-6:]:
            # Find the last + or -
            for i in range(len(at_str) - 1, -1, -1):
                if at_str[i] in ['+', '-']:
                    local_time_str = at_str[:i]
                    offset_str = at_str[i:]
                    break
        else:
            local_time_str = at_str
            offset_str = "Z"
        
        local_dt = datetime.strptime(local_time_str, "%Y-%m-%dT%H:%M:%S")
        
        # Parse offset
        if offset_str == "Z":
            offset_hours = 0
            offset_minutes = 0
        else:
            sign = 1 if offset_str[0] == '+' else -1
            parts = offset_str[1:].split(':')
            offset_hours = sign * int(parts[0])
            offset_minutes = sign * int(parts[1])
        
        # Convert to UTC
        offset = timedelta(hours=offset_hours, minutes=offset_minutes)
        utc_dt = local_dt - offset
        utc_date = utc_dt.date()
        
        # Add to day totals
        if utc_date not in day_totals:
            day_totals[utc_date] = 0
        day_totals[utc_date] += value
    
    # Generate result for each day from first_day to last_day
    result = []
    current_date = first_date
    
    while current_date <= last_date:
        if current_date in day_totals:
            current_total = day_totals[current_date]
            
            # Get baseline: totals from lookback days before current_date
            baseline = []
            check_date = current_date - timedelta(days=1)
            days_checked = 0
            
            while days_checked < lookback:
                if check_date in day_totals:
                    baseline.append(day_totals[check_date])
                check_date -= timedelta(days=1)
                days_checked += 1
            
            # Calculate z-score
            if len(baseline) < 2:
                result.append(None)
            else:
                baseline_mean = mean(baseline)
                baseline_stdev = stdev(baseline)
                
                if baseline_stdev == 0:
                    result.append(None)
                else:
                    z_score = (current_total - baseline_mean) / baseline_stdev
                    result.append(z_score)
        else:
            result.append(None)
        
        current_date += timedelta(days=1)
    
    return result
