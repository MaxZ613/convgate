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
    
    # Convert events to UTC and group by calendar day (UTC)
    daily_totals = {}  # date -> total
    
    for event in events:
        at_str = event["at"]
        value = event["value"]
        
        # Parse the datetime with offset
        # Format: YYYY-MM-DDTHH:MM:SS followed by Z, +HH:MM, or -HH:MM
        if at_str[-1] == 'Z':
            local_dt = datetime.fromisoformat(at_str[:-1])
            offset_minutes = 0
        else:
            # Has offset like +HH:MM or -HH:MM
            if '+' in at_str:
                dt_part, offset_part = at_str.rsplit('+', 1)
                sign = 1
            else:
                dt_part, offset_part = at_str.rsplit('-', 1)
                sign = -1
            
            local_dt = datetime.fromisoformat(dt_part)
            offset_hours, offset_mins = offset_part.split(':')
            offset_minutes = sign * (int(offset_hours) * 60 + int(offset_mins))
        
        # Convert to UTC
        utc_dt = local_dt - timedelta(minutes=offset_minutes)
        utc_date = utc_dt.date()
        
        # Add to daily totals
        if utc_date not in daily_totals:
            daily_totals[utc_date] = 0
        daily_totals[utc_date] += value
    
    # Generate result for each day from first_day to last_day
    result = []
    current_date = first_date
    
    while current_date <= last_date:
        # Get the baseline: totals from lookback days before current_date
        baseline = []
        check_date = current_date - timedelta(days=1)
        days_checked = 0
        
        while days_checked < lookback:
            if check_date in daily_totals:
                baseline.append(daily_totals[check_date])
            check_date -= timedelta(days=1)
            days_checked += 1
        
        # Determine the entry for current_date
        if current_date not in daily_totals:
            # Day has no events
            result.append(None)
        elif len(baseline) < 2:
            # Baseline has fewer than 2 totals
            result.append(None)
        else:
            # Check if all baseline totals are equal
            if len(set(baseline)) == 1:
                # All totals are equal, standard deviation is 0
                result.append(None)
            else:
                # Calculate z-score
                baseline_mean = mean(baseline)
                baseline_stdev = stdev(baseline)  # sample standard deviation
                z_score = (daily_totals[current_date] - baseline_mean) / baseline_stdev
                result.append(z_score)
        
        current_date += timedelta(days=1)
    
    return result
