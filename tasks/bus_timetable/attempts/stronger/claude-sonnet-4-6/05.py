def solve(data):
    from datetime import date, timedelta
    
    calendars = {c['id']: c for c in data['calendars']}
    exceptions = {}
    for e in data['exceptions']:
        exceptions[(e['calendar'], e['day'])] = e['runs']
    
    holidays = set(data['holidays'])
    trips = data['trips']
    updates = {}
    for u in data['updates']:
        updates[(u['trip'], u['day'])] = u
    
    now_str = data['now']
    within = data['within']
    per_line = data['per_line']
    
    now_date_str, now_time_str = now_str.split(' ')
    now_date = date.fromisoformat(now_date_str)
    now_h, now_m = map(int, now_time_str.split(':'))
    now_minutes = now_h * 60 + now_m  # minutes from midnight of now_date
    
    weekday_names = ['mon','tue','wed','thu','fri','sat','sun']
    
    def calendar_runs(cal_id, day_str, d):
        if (cal_id, day_str) in exceptions:
            return exceptions[(cal_id, day_str)]
        cal = calendars[cal_id]
        from_d = date.fromisoformat(cal['from'])
        to_d = date.fromisoformat(cal['to'])
        if d < from_d or d > to_d:
            return False
        if day_str in holidays:
            wd = 6
        else:
            wd = d.weekday()
        return weekday_names[wd] in cal['weekdays']
    
    start_check = now_date - timedelta(days=1)
    end_check = now_date + timedelta(days=(within // 1440) + 2)
    
    board_entries = []
    
    d = start_check
    while d <= end_check:
        d_str = d.isoformat()
        d_offset = (d - now_date).days * 1440  # minutes from now_date midnight to d midnight
        
        for trip in trips:
            cal_id = trip['calendar']
            if not calendar_runs(cal_id, d_str, d):
                continue
            
            first_h, first_m = map(int, trip['first'].split(':'))
            last_h, last_m = map(int, trip['last'].split(':'))
            first_min = first_h * 60 + first_m
            last_min = last_h * 60 + last_m
            every = trip['every']
            
            update = updates.get((trip['id'], d_str))
            delay = None
            cancelled = False
            if update:
                if update['delay'] is None:
                    cancelled = True
                else:
                    delay = update['delay']
            
            t = first_min
            while t <= last_min:
                actual_planned = d_offset + t
                
                if cancelled:
                    actual_expected = None
                elif delay is not None and delay > 0:
                    actual_expected = actual_planned + delay
                else:
                    actual_expected = actual_planned
                
                check_time = actual_expected if actual_expected is not None else actual_planned
                
                if check_time > now_minutes and check_time <= now_minutes + within:
                    plan_clock = actual_planned % 1440
                    planned_str = f"{plan_clock // 60:02d}:{plan_clock % 60:02d}"
                    
                    if actual_expected is not None:
                        exp_clock = actual_expected % 1440
                        expected_str = f"{exp_clock // 60:02d}:{exp_clock % 60:02d}"
                    else:
                        expected_str = None
                    
                    board_entries.append({
                        'line': trip['line'],
                        'trip': trip['id'],
                        'day': d_str,
                        'planned': planned_str,
                        'expected': expected_str,
                        '_planned_abs': actual_planned,
                        '_cancelled': cancelled,
                    })
                
                t += every
        
        d += timedelta(days=1)
    
    # Sort board by planned time, then line, then trip id, then day
    board_entries.sort(key=lambda x: (x['_planned_abs'], x['line'], x['trip'], x['day']))
    
    # Per line filtering: keep first per_line non-cancelled; all cancelled kept
    line_counts = {}
    filtered = []
    for entry in board_entries:
        line = entry['line']
        if entry['_cancelled']:
            filtered.append(entry)
        else:
            count = line_counts.get(line, 0)
            if count < per_line:
                line_counts[line] = count + 1
                filtered.append(entry)
    
    # Re-sort (cancelled may appear between non-cancelled of same planned time)
    filtered.sort(key=lambda x: (x['_planned_abs'], x['line'], x['trip'], x['day']))
    
    return [
        {
            'line': e['line'],
            'trip': e['trip'],
            'day': e['day'],
            'planned': e['planned'],
            'expected': e['expected'],
        }
        for e in filtered
    ]
