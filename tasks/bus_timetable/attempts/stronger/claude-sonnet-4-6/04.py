def solve(data):
    from datetime import date, datetime, timedelta
    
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
    
    now_dt = datetime.strptime(now_str, "%Y-%m-%d %H:%M")
    board_end = now_dt + timedelta(minutes=within)
    
    WEEKDAY_NAMES = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']
    
    def calendar_runs_on(cal_id, day_date):
        day_str = day_date.strftime("%Y-%m-%d")
        if (cal_id, day_str) in exceptions:
            return exceptions[(cal_id, day_str)]
        cal = calendars[cal_id]
        from_date = date.fromisoformat(cal['from'])
        to_date = date.fromisoformat(cal['to'])
        if day_date < from_date or day_date > to_date:
            return False
        if day_str in holidays:
            wd = 'sun'
        else:
            wd = WEEKDAY_NAMES[day_date.weekday()]
        return wd in cal['weekdays']
    
    def parse_hhmm(s):
        h, m = s.split(':')
        return int(h) * 60 + int(m)
    
    now_date = now_dt.date()
    start_check = now_date - timedelta(days=2)
    end_check = board_end.date() + timedelta(days=1)
    
    board_entries = []
    
    for trip in trips:
        trip_id = trip['id']
        line = trip['line']
        cal_id = trip['calendar']
        first_min = parse_hhmm(trip['first'])
        last_min = parse_hhmm(trip['last'])
        every = trip['every']
        
        d = start_check
        while d <= end_check:
            if calendar_runs_on(cal_id, d):
                day_str = d.strftime("%Y-%m-%d")
                d_midnight = datetime(d.year, d.month, d.day, 0, 0)
                
                update = updates.get((trip_id, day_str))
                delay = None
                cancelled = False
                if update:
                    if update['delay'] is None:
                        cancelled = True
                    else:
                        delay = update['delay']
                
                t = first_min
                while t <= last_min:
                    planned_dt = d_midnight + timedelta(minutes=t)
                    
                    if cancelled:
                        expected_dt = None
                        check_dt = planned_dt
                    else:
                        if delay is not None and delay > 0:
                            expected_dt = planned_dt + timedelta(minutes=delay)
                        else:
                            expected_dt = planned_dt
                        check_dt = expected_dt
                    
                    if check_dt > now_dt and check_dt <= board_end:
                        planned_hhmm = planned_dt.strftime("%H:%M")
                        expected_hhmm = expected_dt.strftime("%H:%M") if expected_dt else None
                        board_entries.append({
                            'line': line,
                            'trip': trip_id,
                            'day': day_str,
                            'planned': planned_hhmm,
                            'expected': expected_hhmm,
                            '_planned_dt': planned_dt,
                            '_cancelled': cancelled,
                        })
                    
                    t += every
            d += timedelta(days=1)
    
    board_entries.sort(key=lambda x: (x['_planned_dt'], x['line'], x['trip'], x['day']))
    
    line_counts = {}
    result = []
    
    for entry in board_entries:
        line = entry['line']
        if entry['_cancelled']:
            result.append(entry)
        else:
            count = line_counts.get(line, 0)
            if count < per_line:
                line_counts[line] = count + 1
                result.append(entry)
    
    # Re-sort result to maintain board order (cancelled entries mixed back in)
    result.sort(key=lambda x: (x['_planned_dt'], x['line'], x['trip'], x['day']))
    
    output = []
    for entry in result:
        output.append({
            'line': entry['line'],
            'trip': entry['trip'],
            'day': entry['day'],
            'planned': entry['planned'],
            'expected': entry['expected'],
        })
    
    return output
