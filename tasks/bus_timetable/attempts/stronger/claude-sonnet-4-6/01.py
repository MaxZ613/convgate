def solve(data):
    from datetime import date, datetime, timedelta
    
    calendars = {c['id']: c for c in data['calendars']}
    exceptions = {}  # (calendar_id, day_str) -> runs bool
    for e in data['exceptions']:
        exceptions[(e['calendar'], e['day'])] = e['runs']
    holidays = set(data['holidays'])
    trips = data['trips']
    updates = {}  # (trip_id, day_str) -> delay or None(cancelled)
    for u in data['updates']:
        updates[(u['trip'], u['day'])] = u['delay']
    
    now_str = data['now']
    within = data['within']
    per_line = data['per_line']
    
    now_dt = datetime.strptime(now_str, "%Y-%m-%d %H:%M")
    window_end = now_dt + timedelta(minutes=within)
    
    WEEKDAY_NAMES = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']
    
    def calendar_runs(cal_id, day_date):
        day_str = day_date.strftime("%Y-%m-%d")
        # Check exception first
        if (cal_id, day_str) in exceptions:
            return exceptions[(cal_id, day_str)]
        cal = calendars[cal_id]
        from_date = date.fromisoformat(cal['from'])
        to_date = date.fromisoformat(cal['to'])
        if day_date < from_date or day_date > to_date:
            return False
        # Determine effective weekday
        if day_str in holidays:
            wd = 'sun'
        else:
            wd = WEEKDAY_NAMES[day_date.weekday()]
        return wd in cal['weekdays']
    
    def parse_hhmm(s):
        # Returns minutes from 00:00
        h, m = s.split(':')
        return int(h) * 60 + int(m)
    
    board = []
    
    # We need to check service days that could produce departures in [now+1min, now+within min]
    # Service times go up to 29:59, so a service day can produce departures up to 29:59 after midnight
    # We need to find which service days to check
    # The latest departure time is window_end (now + within minutes)
    # A service day D produces departures from D 00:00 to D+1 05:59 (29:59)
    # So we need service days D where D+0 00:00 <= window_end and D+1 05:59 >= now+1min (effectively)
    # Service day must be: D <= window_end.date() and D >= (now - 29:59).date()
    
    earliest_service_day = (now_dt - timedelta(hours=29, minutes=59)).date()
    latest_service_day = window_end.date()
    
    num_days = (latest_service_day - earliest_service_day).days + 1
    service_days = [earliest_service_day + timedelta(days=i) for i in range(num_days)]
    
    for trip in trips:
        trip_id = trip['id']
        line = trip['line']
        cal_id = trip['calendar']
        first_min = parse_hhmm(trip['first'])
        last_min = parse_hhmm(trip['last'])
        every = trip['every']
        
        for sday in service_days:
            if not calendar_runs(cal_id, sday):
                continue
            
            sday_str = sday.strftime("%Y-%m-%d")
            sday_midnight = datetime(sday.year, sday.month, sday.day)
            
            update_key = (trip_id, sday_str)
            has_update = update_key in updates
            delay = updates.get(update_key)  # None means cancelled
            cancelled = has_update and delay is None
            
            # Generate all departures for this trip on this service day
            t = first_min
            while t <= last_min:
                planned_dt = sday_midnight + timedelta(minutes=t)
                # Clock time (mod 24h)
                clock_minutes = t % (24 * 60)
                planned_clock = f"{clock_minutes // 60:02d}:{clock_minutes % 60:02d}"
                
                if cancelled:
                    expected_dt = None
                    expected_clock = None
                else:
                    if has_update and delay > 0:
                        expected_dt = planned_dt + timedelta(minutes=delay)
                    else:
                        expected_dt = planned_dt
                    exp_min = expected_dt.hour * 60 + expected_dt.minute
                    expected_clock = f"{expected_dt.hour:02d}:{expected_dt.minute:02d}"
                
                # Check if on board
                # Expected time (or planned if cancelled) must be > now and <= window_end
                if cancelled:
                    check_dt = planned_dt
                else:
                    check_dt = expected_dt
                
                if check_dt > now_dt and check_dt <= window_end:
                    board.append({
                        'line': line,
                        'trip': trip_id,
                        'day': sday_str,
                        'planned': planned_clock,
                        'expected': expected_clock,
                        '_planned_dt': planned_dt,
                        '_cancelled': cancelled,
                    })
                
                t += every
    
    # Sort board by planned time, then line, then trip id, then service day
    board.sort(key=lambda x: (x['_planned_dt'], x['line'], x['trip'], x['day']))
    
    # Apply per_line limit: keep first per_line non-cancelled per line, all cancelled
    line_counts = {}
    result = []
    for dep in board:
        line = dep['line']
        cancelled = dep['_cancelled']
        if cancelled:
            result.append(dep)
        else:
            count = line_counts.get(line, 0)
            if count < per_line:
                line_counts[line] = count + 1
                result.append(dep)
    
    # Re-sort result (cancelled ones mixed in need same order)
    result.sort(key=lambda x: (x['_planned_dt'], x['line'], x['trip'], x['day']))
    
    # Clean up internal keys
    output = []
    for dep in result:
        output.append({
            'line': dep['line'],
            'trip': dep['trip'],
            'day': dep['day'],
            'planned': dep['planned'],
            'expected': dep['expected'],
        })
    
    return output
