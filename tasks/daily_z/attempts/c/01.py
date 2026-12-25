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
    daily_totals = {}
    
    for event in events:
        at_str = event["at"]
        value = event["value"]
        
        # Parse the datetime and offset
        # Format: YYYY-MM-DDTHH:MM:SS followed by Z, +HH:MM, or -HH:MM
        if at_str[-1] == 'Z':
            local_dt_str = at_str[:-1]
            offset_str = "+00:00"
        else:
            # Find the last + or -
            for i in range(len(at_str) - 1, -1, -1):
                if at_str[i] in ('+', '-'):
                    local_dt_str = at_str[:i]
                    offset_str = at_str[i:]
                    break
        
        local_dt = datetime.fromisoformat(local_dt_str)
        
        # Parse offset
        sign = 1 if offset_str[0] == '+' else -1
        offset_parts = offset_str[1:].split(':')
        offset_hours = int(offset_parts[0])
        offset_minutes = int(offset_parts[1])
        offset = timedelta(hours=sign * offset_hours, minutes=sign * offset_minutes)
        
        # Convert to UTC
        utc_dt = local_dt - offset
        utc_date = utc_dt.date()
        
        if utc_date not in daily_totals:
            daily_totals[utc_date] = 0
        daily_totals[utc_date] += value
    
    # Generate result for each day
    result = []
    current_date = first_date
    
    while current_date <= last_date:
        if current_date in daily_totals:
            day_total = daily_totals[current_date]
            
            # Get baseline: totals from lookback days before current_date
            baseline = []
            check_date = current_date - timedelta(days=1)
            days_checked = 0
            
            while days_checked < lookback:
                if check_date in daily_totals:
                    baseline.append(daily_totals[check_date])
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
                    z_score = (day_total - baseline_mean) / baseline_stdev
                    result.append(z_score)
        else:
            result.append(None)
        
        current_date += timedelta(days=1)
    
    return result
