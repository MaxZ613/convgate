def solve(data):
    from datetime import datetime, timezone, timedelta
    
    events = data["events"]
    first_day = data["first_day"]
    last_day = data["last_day"]
    
    # Parse first_day and last_day as date strings
    from datetime import date
    
    def parse_date(s):
        return date(int(s[0:4]), int(s[5:7]), int(s[8:10]))
    
    fd = parse_date(first_day)
    ld = parse_date(last_day)
    
    # Build a dict of day -> total
    totals = {}
    cur = fd
    while cur <= ld:
        totals[cur.isoformat()] = 0
        cur += timedelta(days=1)
    
    # Parse each event's UTC day
    for event in events:
        at = event["at"]
        value = event["value"]
        
        # Parse the datetime with offset
        # Format: YYYY-MM-DDTHH:MM:SS followed by Z or +HH:MM or -HH:MM
        # Find the offset part
        dt_part = at[0:19]  # YYYY-MM-DDTHH:MM:SS
        tz_part = at[19:]   # Z or +HH:MM or -HH:MM
        
        # Parse datetime parts
        year = int(dt_part[0:4])
        month = int(dt_part[5:7])
        day = int(dt_part[8:10])
        hour = int(dt_part[11:13])
        minute = int(dt_part[14:16])
        second = int(dt_part[17:19])
        
        # Parse offset
        if tz_part == 'Z':
            offset_minutes = 0
        else:
            sign = 1 if tz_part[0] == '+' else -1
            oh = int(tz_part[1:3])
            om = int(tz_part[4:6])
            offset_minutes = sign * (oh * 60 + om)
        
        # Create timezone-aware datetime
        tz = timezone(timedelta(minutes=offset_minutes))
        dt_local = datetime(year, month, day, hour, minute, second, tzinfo=tz)
        
        # Convert to UTC
        dt_utc = dt_local.astimezone(timezone.utc)
        
        # Get UTC date
        utc_date = dt_utc.date().isoformat()
        
        if utc_date in totals:
            totals[utc_date] += value
    
    # Build result list in order
    result = []
    cur = fd
    while cur <= ld:
        key = cur.isoformat()
        result.append([key, totals[key]])
        cur += timedelta(days=1)
    
    return result
