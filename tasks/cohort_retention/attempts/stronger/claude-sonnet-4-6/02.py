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
    
    # Group events by user
    user_events = {u["id"]: [] for u in users}
    for e in events:
        user_events[e["user"]].append(e)
    
    # User utc_offset
    user_offset = {}
    for u in users:
        s = u["utc_offset"]
        sign = 1 if s[0] == '+' else -1
        oh, om = int(s[1:3]), int(s[4:6])
        user_offset[u["id"]] = timedelta(minutes=sign*(oh*60+om))
    
    # For each user, compute cohort and retention info
    cohort_data = {}  # week_sunday_date -> {users: int, day_info: {day: [observed, retained]}}
    
    for u in users:
        uid = u["id"]
        evs = user_events[uid]
        
        # Find closing time
        closing_time = global_end
        for e in evs:
            if e["type"] in closing_types:
                t = parse_time(e["at"])
                if t < closing_time:
                    closing_time = t
        
        # Find activity events before closing_time (strict)
        activity_evs = []
        for e in evs:
            if e["type"] in activity_types:
                t = parse_time(e["at"])
                if t < closing_time:
                    activity_evs.append(t)
        
        if not activity_evs:
            continue
        
        activity_evs.sort()
        start_time = activity_evs[0]
        returns = activity_evs[1:]  # all except first occurrence (but duplicates at start time are returns)
        # Actually: start is the earliest, others are returns
        # If multiple share earliest time, one is start, others are returns
        # So returns = all activity events except one instance of the minimum
        # activity_evs is sorted; returns = activity_evs[1:]
        
        # Cohort: week in user's local time
        user_tz = timezone(user_offset[uid])
        local_start = start_time.astimezone(user_tz)
        local_date = local_start.date()
        # Find Sunday of this week (weeks run Sun-Sat)
        # weekday(): Monday=0, Sunday=6
        dow = local_date.weekday()  # 0=Mon, 6=Sun
        days_since_sunday = (dow + 1) % 7
        sunday = local_date - timedelta(days=days_since_sunday)
        
        if sunday not in cohort_data:
            cohort_data[sunday] = {"users": 0, "days": {d: [0, 0] for d in days}}
        cohort_data[sunday]["users"] += 1
        
        # For each day N
        return_set = set()  # We need to check if any return falls in day N
        # returns is a list of UTC datetimes
        
        for d in days:
            day_start = start_time + timedelta(hours=24*d)
            day_end = start_time + timedelta(hours=24*(d+1))
            # Observed if whole day lies before end of observation
            # day ends at day_end, observed if day_end <= closing_time
            if day_end <= closing_time:
                cohort_data[sunday]["days"][d][0] += 1
                # Retained if any return in [day_start, day_end)
                for rt in returns:
                    if day_start <= rt < day_end:
                        cohort_data[sunday]["days"][d][1] += 1
                        break
    
    if not cohort_data:
        return []
    
    min_sunday = min(cohort_data.keys())
    max_sunday = max(cohort_data.keys())
    
    result = []
    current = min_sunday
    while current <= max_sunday:
        if current in cohort_data:
            cd = cohort_data[current]
            retention = []
            for d in days:
                obs, ret = cd["days"][d]
                rate = None if obs == 0 else int(ret * 10000 / obs)
                retention.append({"day": d, "observed": obs, "retained": ret, "rate": rate})
            result.append({"week": current.isoformat(), "users": cd["users"], "retention": retention})
        else:
            retention = [{"day": d, "observed": 0, "retained": 0, "rate": None} for d in days]
            result.append({"week": current.isoformat(), "users": 0, "retention": retention})
        current += timedelta(weeks=1)
    
    return result
