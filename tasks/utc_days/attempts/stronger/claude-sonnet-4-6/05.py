def solve(data):
    from datetime import datetime, timezone, timedelta
    
    events = data["events"]
    first_day = data["first_day"]
    last_day = data["last_day"]
    
    # Parse first_day and last_day
    from datetime import date
    
    def parse_date(s):
        y, m, d = s.split('-')
        return date(int(y), int(m), int(d))
    
    fd = parse_date(first_day)
    ld = parse_date(last_day)
    
    # Build dict of day -> total
    totals = {}
    cur = fd
    while cur <= ld:
        totals[cur.isoformat()] = 0
        cur += timedelta(days=1)
    
    # Parse each event's UTC day
    for event in events:
        at = event["at"]
        value = event["value"]
        
        # Parse the datetime string
        # Format: YYYY-MM-DDTHH:MM:SS followed by Z or +HH:MM or -HH:MM
        if at.endswith('Z'):
            dt_str = at[:-1]
            offset_minutes = 0
        else:
            # Find the offset: last +/- that's not part of the date/time
            # The offset starts after the seconds part (position 19)
            dt_str = at[:19]
            offset_str = at[19:]
            sign = 1 if offset_str[0] == '+' else -1
            oh, om = offset_str[1:].split(':')
            offset_minutes = sign * (int(oh) * 60 + int(om))
        
        # Parse local datetime
        year = int(dt_str[0:4])
        month = int(dt_str[5:7])
        day = int(dt_str[8:10])
        hour = int(dt_str[11:13])
        minute = int(dt_str[14:16])
        second = int(dt_str[17:19])
        
        # Convert to UTC
        # UTC = local - offset
        local_dt = datetime(year, month, day, hour, minute, second)
        utc_dt = local_dt - timedelta(minutes=offset_minutes)
        
        utc_day = utc_dt.date().isoformat()
        
        if utc_day in totals:
            totals[utc_day] += value
    
    # Build result list in order
    result = []
    cur = fd
    while cur <= ld:
        key = cur.isoformat()
        result.append([key, totals[key]])
        cur += timedelta(days=1)
    
    return result
