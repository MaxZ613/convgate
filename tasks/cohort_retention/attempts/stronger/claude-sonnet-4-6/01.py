def solve(data):
    from datetime import datetime, timedelta, timezone, date
    
    def parse_time(s):
        dt_part = s[:19]
        off_part = s[19:]
        sign = 1 if off_part[0] == '+' else -1
        oh, om = int(off_part[1:3]), int(off_part[4:6])
        offset_minutes = sign * (oh * 60 + om)
        tz = timezone(timedelta(minutes=offset_minutes))
        dt = datetime.strptime(dt_part, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=tz)
        return dt.astimezone(timezone.utc)
    
    observed_until_dt = parse_time(data['observed_until'])
    activity_types = set(data['activity_types'])
    closing_types = set(data['closing_types'])
    days_list = data['days']
    
    users = {}
    for u in data['users']:
        off_part = u['utc_offset']
        sign = 1 if off_part[0] == '+' else -1
        oh, om = int(off_part[1:3]), int(off_part[4:6])
        offset_minutes = sign * (oh * 60 + om)
        users[u['id']] = {'utc_offset': timedelta(minutes=offset_minutes), 'events': []}
    
    for e in data['events']:
        uid = e['user']
        dt_utc = parse_time(e['at'])
        users[uid]['events'].append({'type': e['type'], 'at_utc': dt_utc})
    
    cohort_data = {}
    
    for uid, uinfo in users.items():
        events = uinfo['events']
        utc_offset = uinfo['utc_offset']
        
        closing_times = [e['at_utc'] for e in events if e['type'] in closing_types]
        if closing_times:
            obs_end = min(min(closing_times), observed_until_dt)
        else:
            obs_end = observed_until_dt
        
        activity_events = [e['at_utc'] for e in events 
                          if e['type'] in activity_types and e['at_utc'] < obs_end]
        
        if not activity_events:
            continue
        
        start_utc = min(activity_events)
        
        returns = activity_events[:]
        returns.remove(start_utc)
        
        local_start = start_utc + utc_offset
        local_date = local_start.date()
        dow = local_date.weekday()  # Mon=0, Sun=6
        days_since_sunday = (dow + 1) % 7
        sunday = local_date - timedelta(days=days_since_sunday)
        
        if sunday not in cohort_data:
            cohort_data[sunday] = []
        
        cohort_data[sunday].append({
            'start_utc': start_utc,
            'obs_end': obs_end,
            'returns': returns,
        })
    
    if not cohort_data:
        return []
    
    min_week = min(cohort_data.keys())
    max_week = max(cohort_data.keys())
    
    result = []
    current = min_week
    while current <= max_week:
        users_in_cohort = cohort_data.get(current, [])
        retention = []
        for day in days_list:
            observed_count = 0
            retained_count = 0
            for u in users_in_cohort:
                day_start = u['start_utc'] + timedelta(days=day)
                day_end = day_start + timedelta(days=1)
                if day_end <= u['obs_end']:
                    observed_count += 1
                    has_return = any(day_start <= r < day_end for r in u['returns'])
                    if has_return:
                        retained_count += 1
            rate = None
            if observed_count > 0:
                rate = int(retained_count * 10000 / observed_count)
            retention.append({'day': day, 'observed': observed_count, 
                             'retained': retained_count, 'rate': rate})
        result.append({
            'week': current.strftime('%Y-%m-%d'),
            'users': len(users_in_cohort),
            'retention': retention
        })
        current += timedelta(weeks=1)
    
    return result
