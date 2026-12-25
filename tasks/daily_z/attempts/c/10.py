import json
from datetime import datetime, timedelta, timezone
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
    daily_totals = {}  # date -> total value
    
    for event in events:
        at_str = event["at"]
        value = event["value"]
        
        # Parse the datetime with offset
        # Format: YYYY-MM-DDTHH:MM:SS followed by Z, +HH:MM or -HH:MM
        if at_str.endswith("Z"):
            dt_part = at_str[:-1]
            offset = timezone.utc
        else:
            # Find the offset part
            if "+" in at_str:
                dt_part, offset_str = at_str.rsplit("+", 1)
                sign = 1
            else:
                dt_part, offset_str = at_str.rsplit("-", 1)
                sign = -1
            
            # Parse offset
            hours, minutes = map(int, offset_str.split(":"))
            offset_seconds = sign * (hours * 3600 + minutes * 60)
            offset = timezone(timedelta(seconds=offset_seconds))
        
        # Parse datetime
        local_dt = datetime.fromisoformat(dt_part).replace(tzinfo=offset)
        utc_dt = local_dt.astimezone(timezone.utc)
        utc_date = utc_dt.date()
        
        if utc_date not in daily_totals:
            daily_totals[utc_date] = 0
        daily_totals[utc_date] += value
    
    # Generate result for each day from first_day to last_day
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
            # No events on this day
            result.append(None)
        
        current_date += timedelta(days=1)
    
    return result
