from datetime import datetime, timedelta, timezone

def solve(data):
    events = data["events"]
    first_day = data["first_day"]
    last_day = data["last_day"]
    
    fy, fm, fd = map(int, first_day.split("-"))
    ly, lm, ld = map(int, last_day.split("-"))
    
    first_date = datetime(fy, fm, fd, tzinfo=timezone.utc)
    last_date = datetime(ly, lm, ld, tzinfo=timezone.utc)
    
    num_days = (last_date - first_date).days + 1
    
    totals = {}
    d = first_date
    days_list = []
    for i in range(num_days):
        day_str = d.strftime("%Y-%m-%d")
        days_list.append(day_str)
        totals[day_str] = 0
        d += timedelta(days=1)
    
    for event in events:
        at = event["at"]
        value = event["value"]
        
        if at.endswith("Z"):
            dt_str = at[:-1]
            offset = timedelta(0)
        else:
            sign = at[-6]
            hh = int(at[-5:-3])
            mm = int(at[-2:])
            dt_str = at[:-6]
            offset = timedelta(hours=hh, minutes=mm)
            if sign == "-":
                offset = -offset
        
        naive_dt = datetime.strptime(dt_str, "%Y-%m-%dT%H:%M:%S")
        utc_dt = naive_dt - offset
        utc_dt = utc_dt.replace(tzinfo=timezone.utc)
        
        day_str = utc_dt.strftime("%Y-%m-%d")
        
        if day_str in totals:
            totals[day_str] += value
    
    result = [[day, totals[day]] for day in days_list]
    return result
