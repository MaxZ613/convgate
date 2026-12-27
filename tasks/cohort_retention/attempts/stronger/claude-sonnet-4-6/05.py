def solve(data):
    from datetime import datetime, timedelta, timezone, date
    
    def parse_time(s):
        # Format: YYYY-MM-DDTHH:MM:SS+HH:MM or -HH:MM
        # Split at T, then find offset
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
    
    def get_week_sunday(dt_utc, utc_offset_td):
        # Convert to user's local time
        local_dt = dt_utc + utc_offset_td
        local_date = local_dt.date()
        # weekday(): Monday=0, Sunday=6
        # We want Sunday as start of week
        # days since sunday: (weekday + 1) % 7
        days_since_sunday = (local_date.weekday() + 1) % 7
        sunday = local_date - timedelta(days=days_since_sunday)
        return sunday
    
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
    
    cohort_data = {}  # sunday_date -> list of user info
    
    for user in data['users']:
        uid = user['id']
        utc_offset_td = parse_offset(user['utc_offset'])
        events = user_events[uid]
        
        # Parse event times
        parsed_events = [(parse_time(ev['at']), ev['type']) for ev in events]
        
        # Find closing time
        closing_times = [t for t, typ in parsed_events if typ in closing_types]
        if closing_times:
            obs_end = min(observed_until, min(closing_times))
        else:
            obs_end = observed_until
        
        # Filter activity events: not ignored (before obs_end), type in activity_types
        activity_events = sorted([t for t, typ in parsed_events if typ in activity_types and t < obs_end])
        
        if not activity_events:
            continue
        
        start = activity_events[0]
        returns = activity_events[1:]  # all others are returns
        
        # Cohort: week of start in user's offset
        sunday = get_week_sunday(start, utc_offset_td)
        
        if sunday not in cohort_data:
            cohort_data[sunday] = []
        
        cohort_data[sunday].append({
            'start': start,
            'obs_end': obs_end,
            'returns': returns,
        })
    
    if not cohort_data:
        return []
    
    min_sunday = min(cohort_data.keys())
    max_sunday = max(cohort_data.keys())
    
    result = []
    current = min_sunday
    while current <= max_sunday:
        users_in_cohort = cohort_data.get(current, [])
        retention = []
        for day_n in days_list:
            observed = 0
            retained = 0
            for u in users_in_cohort:
                start = u['start']
                obs_end = u['obs_end']
                day_start = start + timedelta(hours=24 * day_n)
                day_end = start + timedelta(hours=24 * (day_n + 1))
                # Observed if whole day lies before obs_end: day_end <= obs_end
                if day_end <= obs_end:
                    observed += 1
                    # Retained if has return in [day_start, day_end)
                    for r in u['returns']:
                        if day_start <= r < day_end:
                            retained += 1
                            break
            rate = None
            if observed > 0:
                rate = int((retained * 10000) // observed)
            retention.append({'day': day_n, 'observed': observed, 'retained': retained, 'rate': rate})
        result.append({'week': current.strftime('%Y-%m-%d'), 'users': len(users_in_cohort), 'retention': retention})
        current += timedelta(weeks=1)
    
    return result
