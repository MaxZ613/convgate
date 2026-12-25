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
    
    # Convert events to UTC and group by UTC date
    day_totals = {}  # UTC date -> total value
    
    for event in events:
        at_str = event["at"]
        value = event["value"]
        
        # Parse the datetime and offset
        if at_str.endswith("Z"):
            dt_part = at_str[:-1]
            offset_minutes = 0
        else:
            dt_part = at_str[:-6]
            offset_str = at_str[-6:]
            sign = 1 if offset_str[0] == '+' else -1
            hours, minutes = offset_str[1:].split(':')
            offset_minutes = sign * (int(hours) * 60 + int(minutes))
        
        # Parse local time and convert to UTC
        local_dt = datetime.strptime(dt_part, "%Y-%m-%dT%H:%M:%S")
        utc_dt = local_dt - timedelta(minutes=offset_minutes)
        utc_date = utc_dt.date()
        
        if utc_date not in day_totals:
            day_totals[utc_date] = 0
        day_totals[utc_date] += value
    
    # Generate result for each day from first_day to last_day
    result = []
    current_date = first_date
    
    while current_date <= last_date:
        if current_date not in day_totals:
            # No events on this day
            result.append(None)
        else:
            # Get baseline: lookback days before current_date with events
            baseline_values = []
            baseline_date = current_date - timedelta(days=1)
            days_counted = 0
            
            # Go back looking for days with events, up to lookback days
            while days_counted < lookback:
                if baseline_date in day_totals:
                    baseline_values.append(day_totals[baseline_date])
                    days_counted += 1
                baseline_date -= timedelta(days=1)
            
            if len(baseline_values) < 2:
                result.append(None)
            else:
                baseline_mean = mean(baseline_values)
                baseline_stdev = stdev(baseline_values)
                
                if baseline_stdev == 0:
                    result.append(None)
                else:
                    day_total = day_totals[current_date]
                    score = (day_total - baseline_mean) / baseline_stdev
                    result.append(score)
        
        current_date += timedelta(days=1)
    
    return result
