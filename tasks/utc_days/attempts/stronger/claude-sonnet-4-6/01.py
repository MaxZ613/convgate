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
    
    # Build list of all days
    days = []
    current = fd
    while current <= ld:
        days.append(current)
        current += timedelta(days=1)
    
    # Initialize totals
    totals = {d: 0 for d in days}
    
    # Parse each event
    def parse_event_at(at_str):
        # Format: YYYY-MM-DDTHH:MM:SS followed by Z or +HH:MM or -HH:MM
        # Find T
        t_idx = at_str.index('T')
        date_part = at_str[:t_idx]
        rest = at_str[t_idx+1:]
        
        # rest is HH:MM:SS followed by offset
        # offset starts at position 8
        time_part = rest[:8]
        offset_part = rest[8:]
        
        # Parse offset
        if offset_part == 'Z':
            offset = timedelta(0)
        else:
            sign = 1 if offset_part[0] == '+' else -1
            oh, om = offset_part[1:].split(':')
            offset = sign * timedelta(hours=int(oh), minutes=int(om))
        
        # Parse date and time
        y, mo, d = date_part.split('-')
        hh, mm, ss = time_part.split(':')
        
        # Create datetime in local time, then convert to UTC
        # local = UTC + offset => UTC = local - offset
        local_dt = datetime(int(y), int(mo), int(d), int(hh), int(mm), int(ss))
        utc_dt = local_dt - offset
        
        return utc_dt.date()
    
    for event in events:
        utc_date = parse_event_at(event["at"])
        # Convert to date object for comparison
        # utc_dt.date() returns a datetime.date
        if fd <= utc_date <= ld:
            totals[utc_date] += event["value"]
    
    # Build result
    result = []
    for d in days:
        day_str = d.strftime('%Y-%m-%d')
        result.append([day_str, totals[d]])
    
    return result
