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
    
    # Convert events to UTC and group by UTC date
    utc_totals = {}  # date -> total value
    
    for event in events:
        at_str = event["at"]
        value = event["value"]
        
        # Parse the datetime and offset
        # Format: YYYY-MM-DDTHH:MM:SS followed by Z, +HH:MM, or -HH:MM
        if at_str[-1] == 'Z':
            dt_part = at_str[:-1]
            offset_hours = 0
            offset_minutes = 0
        else:
            # Find the last + or - for the offset
            for i in range(len(at_str) - 1, -1, -1):
                if at_str[i] in ('+', '-'):
                    dt_part = at_str[:i]
                    sign = 1 if at_str[i] == '+' else -1
                    offset_str = at_str[i+1:]
                    offset_hours, offset_minutes = map(int, offset_str.split(':'))
                    offset_hours *= sign
                    offset_minutes *= sign
                    break
        
        # Parse the datetime part
        local_dt = datetime.strptime(dt_part, "%Y-%m-%dT%H:%M:%S")
        
        # Convert to UTC by subtracting the offset
        utc_dt = local_dt - timedelta(hours=offset_hours, minutes=offset_minutes)
        utc_date = utc_dt.date()
        
        # Add to totals
        if utc_date not in utc_totals:
            utc_totals[utc_date] = 0
        utc_totals[utc_date] += value
    
    # Generate results for each day from first_day to last_day
    result = []
    current_date = first_date
    
    while current_date <= last_date:
        # Get baseline: totals from lookback days before current_date
        baseline = []
        check_date = current_date - timedelta(days=1)
        days_checked = 0
        
        while days_checked < lookback:
            if check_date in utc_totals:
                baseline.append(utc_totals[check_date])
            check_date -= timedelta(days=1)
            days_checked += 1
        
        # Check if current day has events
        if current_date not in utc_totals:
            result.append(None)
        elif len(baseline) < 2:
            result.append(None)
        else:
            # Check if all baseline values are equal
            if len(set(baseline)) == 1:
                result.append(None)
            else:
                baseline_mean = mean(baseline)
                baseline_stdev = stdev(baseline)
                
                if baseline_stdev == 0:
                    result.append(None)
                else:
                    day_total = utc_totals[current_date]
                    score = (day_total - baseline_mean) / baseline_stdev
                    result.append(score)
        
        current_date += timedelta(days=1)
    
    return result
