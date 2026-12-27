from datetime import datetime, timedelta, date, timezone
import statistics

def solve(data):
    events = data["events"]
    first_day = date.fromisoformat(data["first_day"])
    last_day = date.fromisoformat(data["last_day"])
    lookback = data["lookback"]
    
    day_totals = {}
    
    for ev in events:
        at = ev["at"]
        value = ev["value"]
        
        if at.endswith("Z"):
            offset_sign = 1
            offset_hh = 0
            offset_mm = 0
            dt_str = at[:-1]
        else:
            sign_char = at[-6]
            offset_sign = 1 if sign_char == '+' else -1
            offset_hh = int(at[-5:-3])
            offset_mm = int(at[-2:])
            dt_str = at[:-6]
        
        local_dt = datetime.fromisoformat(dt_str)
        offset_minutes = offset_sign * (offset_hh * 60 + offset_mm)
        offset = timedelta(minutes=offset_minutes)
        
        utc_dt = local_dt - offset
        utc_date = utc_dt.date()
        
        day_totals[utc_date] = day_totals.get(utc_date, 0) + value
    
    result = []
    d = first_day
    while d <= last_day:
        if d not in day_totals:
            result.append(None)
        else:
            total = day_totals[d]
            baseline = []
            cur = d - timedelta(days=1)
            for _ in range(lookback):
                if cur in day_totals:
                    baseline.append(day_totals[cur])
                cur -= timedelta(days=1)
            
            if len(baseline) < 2:
                result.append(None)
            else:
                mean = statistics.mean(baseline)
                stdev = statistics.stdev(baseline)
                if stdev == 0:
                    result.append(None)
                else:
                    result.append((total - mean) / stdev)
        
        d += timedelta(days=1)
    
    return result
