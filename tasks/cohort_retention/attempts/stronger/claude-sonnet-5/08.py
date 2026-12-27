from datetime import datetime, timedelta, timezone

def parse_dt(s):
    # format YYYY-MM-DDTHH:MM:SS+HH:MM or -HH:MM
    main = s[:19]
    off = s[19:]
    sign = 1 if off[0] == '+' else -1
    oh = int(off[1:3])
    om = int(off[4:6])
    offset = timedelta(hours=oh, minutes=om) * sign
    naive = datetime.strptime(main, "%Y-%m-%dT%H:%M:%S")
    utc = naive - offset
    return utc.replace(tzinfo=timezone.utc)

def parse_offset(s):
    sign = 1 if s[0] == '+' else -1
    oh = int(s[1:3])
    om = int(s[4:6])
    return timedelta(hours=oh, minutes=om) * sign

def solve(data):
    observed_until = parse_dt(data["observed_until"])
    activity_types = set(data["activity_types"])
    closing_types = set(data["closing_types"])
    days = data["days"]
    users = data["users"]
    events = data["events"]
    
    events_by_user = {}
    for e in events:
        events_by_user.setdefault(e["user"], []).append(e)
    
    cohort_data = {}  # week date -> list of users' retention info
    
    for u in users:
        uid = u["id"]
        uoff = parse_offset(u["utc_offset"])
        uevents = events_by_user.get(uid, [])
        
        # parse all events with utc time
        parsed = []
        for e in uevents:
            t = parse_dt(e["at"])
            parsed.append((t, e["type"]))
        
        # end of observation
        end_obs = observed_until
        for t, typ in parsed:
            if typ in closing_types:
                if t < end_obs:
                    end_obs = t
        
        # activity events not ignored (before end_obs) and type in activity_types
        activity_events = [t for t, typ in parsed if typ in activity_types and t < end_obs]
        
        if not activity_events:
            continue
        
        start = min(activity_events)
        
        returns = [t for t in activity_events if t > start]
        
        # cohort week: calendar week in user's own offset, holding the start
        local_start = start + uoff
        # find Sunday of that week
        # weekday(): Monday=0 ... Sunday=6
        days_since_sunday = (local_start.weekday() + 1) % 7
        sunday_date = (local_start - timedelta(days=days_since_sunday)).date()
        
        week_key = sunday_date
        
        retention_info = []
        for n in days:
            day_start = start + timedelta(hours=24*n)
            day_end = day_start + timedelta(hours=24)
            observed = day_end <= end_obs
            retained = False
            if observed:
                for t in returns:
                    if day_start <= t < day_end:
                        retained = True
                        break
            retention_info.append((observed, retained))
        
        if week_key not in cohort_data:
            cohort_data[week_key] = []
        cohort_data[week_key].append(retention_info)
    
    if not cohort_data:
        return []
    
    min_week = min(cohort_data.keys())
    max_week = max(cohort_data.keys())
    
    result = []
    week = min_week
    while week <= max_week:
        users_list = cohort_data.get(week, [])
        num_users = len(users_list)
        
        retention = []
        for idx, n in enumerate(days):
            observed_count = 0
            retained_count = 0
            for info in users_list:
                obs, ret = info[idx]
                if obs:
                    observed_count += 1
                    if ret:
                        retained_count += 1
            if observed_count == 0:
                rate = None
            else:
                rate = (retained_count * 10000) // observed_count
            retention.append({
                "day": n,
                "observed": observed_count,
                "retained": retained_count,
                "rate": rate
            })
        
        result.append({
            "week": week.strftime("%Y-%m-%d"),
            "users": num_users,
            "retention": retention
        })
        
        week = week + timedelta(days=7)
    
    return result
