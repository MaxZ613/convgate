import json
from datetime import datetime, timedelta, timezone

def solve(data):
    events = data["events"]
    first_day = data["first_day"]
    last_day = data["last_day"]
    lookback = data["lookback"]
    
    # Parse dates
    first_date = datetime.strptime(first_day, "%Y-%m-%d").date()
    last_date = datetime.strptime(last_day, "%Y-%m-%d").date()
    
    # Convert events to UTC and group by calendar day (UTC)
    daily_totals = {}
    
    for event in events:
        at = event["at"]
        value = event["value"]
        
        # Parse the datetime and offset
        # Format: YYYY-MM-DDTHH:MM:SS followed by Z, +HH:MM, or -HH:MM
        if at[-1] == 'Z':
            local_dt = datetime.fromisoformat(at[:-1])
            offset = timedelta(0)
        else:
            # Has +HH:MM or -HH:MM
            dt_part = at[:-6]
            offset_part = at[-6:]
            local_dt = datetime.fromisoformat(dt_part)
            
            sign = 1 if offset_part[0] == '+' else -1
            hours = int(offset_part[1:3])
            minutes = int(offset_part[4:6])
            offset = timedelta(hours=sign * hours, minutes=sign * minutes)
        
        # Convert to UTC
        utc_dt = local_dt - offset
        utc_date = utc_dt.date()
        
        if utc_date not in daily_totals:
            daily_totals[utc_date] = 0
        daily_totals[utc_date] += value
    
    # Generate all dates in range
    result = []
    current_date = first_date
    
    while current_date <= last_date:
        # Get baseline: totals from lookback days before current_date
        baseline = []
        check_date = current_date - timedelta(days=1)
        days_checked = 0
        
        while days_checked < lookback:
            if check_date in daily_totals:
                baseline.append(daily_totals[check_date])
            check_date -= timedelta(days=1)
            days_checked += 1
        
        # Calculate entry for current_date
        if current_date not in daily_totals:
            # No events on this day
            result.append(None)
        elif len(baseline) < 2:
            # Baseline has fewer than 2 totals
            result.append(None)
        else:
            # Calculate mean and standard deviation of baseline
            mean = sum(baseline) / len(baseline)
            
            # Sample standard deviation (n-1 denominator)
            variance = sum((x - mean) ** 2 for x in baseline) / (len(baseline) - 1)
            std_dev = variance ** 0.5
            
            if std_dev == 0:
                # All baseline totals are equal
                result.append(None)
            else:
                day_total = daily_totals[current_date]
                score = (day_total - mean) / std_dev
                result.append(score)
        
        current_date += timedelta(days=1)
    
    return result
