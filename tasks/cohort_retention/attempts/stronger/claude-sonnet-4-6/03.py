def solve(data):
    from datetime import datetime, timedelta, timezone, date
    
    observed_until_str = data["observed_until"]
    activity_types = set(data["activity_types"])
    closing_types = set(data["closing_types"])
    days = data["days"]
    users = data["users"]
    events = data["events"]
    
    def parse_time(s):
        # Format: YYYY-MM-DDTHH:MM:SS+HH:MM or -HH:MM
        # Split at T, then find offset
        dt_part = s[:19]
        offset_part = s[19:]
        sign = 1 if offset_part[0] == '+' else -1
        oh, om = int(offset_part[1:3]), int(offset_part[4:6])
        offset_minutes = sign * (oh * 60 + om)
        tz = timezone(timedelta(minutes=offset_minutes))
        dt = datetime.strptime(dt_part, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=tz)
        # Convert to UTC
        return dt.astimezone(timezone.utc)
    
    global_end = parse_time(observed_until_str)
    
    # Parse user UTC offsets
    user_offset = {}
    for u in users:
        s = u["utc_offset"]
        sign = 1 if s[0] == '+' else -1
        oh, om = int(s[1:3]), int(s[4:6])
        user_offset[u["id"]] = timedelta(minutes=sign*(oh*60+om))
    
    # Group events by user
    from collections import defaultdict
    user_events = defaultdict(list)
    for e in events:
        user_events[e["user"]].append(e)
    
    # For each user, compute cohort and day stats
    cohort_data = {}  # cohort_sunday_date -> {users, day_stats: {day: [observed_count, retained_count]}}
    
    all_cohort_sundays = []
    
    user_info = {}
    
    for u in users:
        uid = u["id"]
        offset = user_offset[uid]
        evs = user_events[uid]
        
        # Find closing time
        closing_time = global_end
        for e in evs:
            if e["type"] in closing_types:
                t = parse_time(e["at"])
                if t < closing_time:
                    closing_time = t
        
        # Get activity events before closing_time
        activity_evs = []
        for e in evs:
            if e["type"] in activity_types:
                t = parse_time(e["at"])
                if t < closing_time:
                    activity_evs.append(t)
        
        if not activity_evs:
            continue
        
        # Sort activity events
        activity_evs.sort()
        
        start_time = activity_evs[0]
        returns = activity_evs[1:]  # all except first (start)
        
        # Determine cohort: week (Sun-Sat) containing start in user's offset
        local_start = start_time + offset
        local_date = local_start.date()
        # weekday(): Monday=0, Sunday=6
        # We need Sunday as start of week
        dow = local_date.weekday()  # Mon=0..Sun=6
        days_since_sunday = (dow + 1) % 7  # Sun=0, Mon=1, ..., Sat=6
        sunday = local_date - timedelta(days=days_since_sunday)
        
        if sunday not in cohort_data:
            cohort_data[sunday] = {"users": 0, "day_stats": {d: [0, 0] for d in days}}
        cohort_data[sunday]["users"] += 1
        
        # For each day N
        for d in days:
            day_start = start_time + timedelta(hours=24*d)
            day_end = start_time + timedelta(hours=24*(d+1))
            # Observed if whole day lies before end of observation: day_end <= closing_time
            if day_end <= closing_time:
                cohort_data[sunday]["day_stats"][d][0] += 1
                # Retained if at least one return in [day_start, day_end)
                retained = any(day_start <= r < day_end for r in returns)
                if retained:
                    cohort_data[sunday]["day_stats"][d][1] += 1
    
    if not cohort_data:
        return []
    
    min_sunday = min(cohort_data.keys())
    max_sunday = max(cohort_data.keys())
    
    result = []
    cur = min_sunday
    while cur <= max_sunday:
        if cur in cohort_data:
            cd = cohort_data[cur]
        else:
            cd = {"users": 0, "day_stats": {d: [0, 0] for d in days}}
        
        retention = []
        for d in days:
            obs, ret = cd["day_stats"][d]
            if obs == 0:
                rate = None
            else:
                rate = int(ret * 10000 // obs)
            retention.append({"day": d, "observed": obs, "retained": ret, "rate": rate})
        
        result.append({"week": cur.strftime("%Y-%m-%d"), "users": cd["users"], "retention": retention})
        cur += timedelta(weeks=1)
    
    return result
