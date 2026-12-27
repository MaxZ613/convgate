def solve(data):
    from datetime import datetime, timedelta, timezone
    
    def parse_time(s):
        # Format: YYYY-MM-DDTHH:MM:SS+HH:MM or -HH:MM
        dt_part = s[:19]
        off_part = s[19:]
        sign = 1 if off_part[0] == '+' else -1
        oh, om = int(off_part[1:3]), int(off_part[4:6])
        offset_minutes = sign * (oh * 60 + om)
        tz = timezone(timedelta(minutes=offset_minutes))
        dt = datetime.strptime(dt_part, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=tz)
        return dt.astimezone(timezone.utc)
    
    def parse_offset(s):
        sign = 1 if s[0] == '+' else -1
        oh, om = int(s[1:3]), int(s[4:6])
        return timedelta(minutes=sign * (oh * 60 + om))
    
    observed_until = parse_time(data['observed_until'])
    activity_types = set(data['activity_types'])
    closing_types = set(data['closing_types'])
    days_list = data['days']
    
    users_map = {u['id']: u for u in data['users']}
    
    # Group events by user
    from collections import defaultdict
    user_events = defaultdict(list)
    for ev in data['events']:
        user_events[ev['user']].append(ev)
    
    # Process each user
    # cohort_key -> list of (start_utc, obs_end_utc, set of return times)
    cohorts = defaultdict(list)
    
    for uid, udata in users_map.items():
        utc_off = parse_offset(udata['utc_offset'])
        events = user_events[uid]
        
        # Parse event times
        parsed_events = [(parse_time(ev['at']), ev['type']) for ev in events]
        
        # Find earliest closing event
        closing_events = [t for t, typ in parsed_events if typ in closing_types]
        if closing_events:
            obs_end = min(closing_events)
            if obs_end > observed_until:
                obs_end = observed_until
        else:
            obs_end = observed_until
        
        # Filter activity events (not ignored = strictly before obs_end)
        activity_events = sorted([t for t, typ in parsed_events if typ in activity_types and t < obs_end])
        
        if not activity_events:
            continue
        
        start = activity_events[0]
        returns = activity_events[1:]  # all after start (may have duplicates)
        
        # Determine cohort week (Sunday) in user's local time
        local_start = start + utc_off
        local_date = local_start.date()
        # weekday(): Monday=0, Sunday=6
        # We want Sunday as start of week
        dow = local_date.weekday()  # Mon=0..Sun=6
        days_since_sunday = (dow + 1) % 7
        sunday = local_date - timedelta(days=days_since_sunday)
        
        cohort_key = sunday
        cohorts[cohort_key].append((start, obs_end, returns))
    
    if not cohorts:
        return []
    
    # Generate all weeks from min to max cohort
    min_week = min(cohorts.keys())
    max_week = max(cohorts.keys())
    
    result = []
    current = min_week
    while current <= max_week:
        users_in_cohort = cohorts.get(current, [])
        retention = []
        for day in days_list:
            observed = 0
            retained = 0
            for (start, obs_end, returns) in users_in_cohort:
                day_begin = start + timedelta(hours=24 * day)
                day_end = start + timedelta(hours=24 * (day + 1))
                # Observed if whole day lies before obs_end: day_end <= obs_end
                if day_end <= obs_end:
                    observed += 1
                    # Retained if at least one return in [day_begin, day_end)
                    for rt in returns:
                        if day_begin <= rt < day_end:
                            retained += 1
                            break
            if observed == 0:
                rate = None
            else:
                rate = (retained * 10000) // observed
            retention.append({"day": day, "observed": observed, "retained": retained, "rate": rate})
        
        result.append({
            "week": current.strftime("%Y-%m-%d"),
            "users": len(users_in_cohort),
            "retention": retention
        })
        current += timedelta(weeks=1)
    
    return result
