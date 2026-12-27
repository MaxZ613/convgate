def solve(data):
    from datetime import date, datetime, timedelta
    
    calendars = {c['id']: c for c in data['calendars']}
    exceptions = {}  # (calendar_id, day_str) -> runs bool
    for e in data['exceptions']:
        exceptions[(e['calendar'], e['day'])] = e['runs']
    
    holidays = set(data['holidays'])
    trips = data['trips']
    updates = {}  # (trip_id, day_str) -> update
    for u in data['updates']:
        updates[(u['trip'], u['day'])] = u
    
    now_str = data['now']
    within = data['within']
    per_line = data['per_line']
    
    now_dt = datetime.strptime(now_str, "%Y-%m-%d %H:%M")
    board_end = now_dt + timedelta(minutes=within)
    
    weekday_map = {'mon':0,'tue':1,'wed':2,'thu':3,'fri':4,'sat':5,'sun':6}
    
    def calendar_runs_on(cal, day_str):
        # Check exception first
        if (cal['id'], day_str) in exceptions:
            return exceptions[(cal['id'], day_str)]
        # Check period
        d = date.fromisoformat(day_str)
        from_d = date.fromisoformat(cal['from'])
        to_d = date.fromisoformat(cal['to'])
        if not (from_d <= d <= to_d):
            return False
        # Determine effective weekday (holiday -> Sunday)
        if day_str in holidays:
            wd = 6  # Sunday
        else:
            wd = d.weekday()
        wd_names = [k for k,v in weekday_map.items() if v == wd]
        wd_name = wd_names[0]
        return wd_name in cal['weekdays']
    
    def parse_hhmm(s):
        # Returns minutes from 00:00, may be > 1440
        parts = s.split(':')
        return int(parts[0]) * 60 + int(parts[1])
    
    # Determine date range to check
    # Service days can be up to 29:59 past midnight, so a departure at 29:59 on day D
    # is a clock time of 05:59 on day D+1
    # We need service days where some departure falls in (now, now+within]
    # The latest a departure can be in clock time is board_end
    # Service day can range from: earliest possible service day
    
    # For a service day D, departures happen from D+first_minutes to D+last_minutes (clock time)
    # We want those that fall in (now_dt, board_end]
    # So service days to check: from (now_dt - 30h) to board_end (date portion)
    
    start_check = now_dt - timedelta(hours=30)
    end_check = board_end
    
    all_departures = []
    
    for trip in trips:
        cal = calendars[trip['calendar']]
        first_min = parse_hhmm(trip['first'])
        last_min = parse_hhmm(trip['last'])
        every = trip['every']
        
        # Generate departure offsets for the trip on a given service day
        dep_offsets = []
        t = first_min
        while t <= last_min:
            dep_offsets.append(t)
            t += every
        
        # Check service days
        d = start_check.date()
        end_date = end_check.date() + timedelta(days=1)
        while d <= end_date:
            day_str = d.isoformat()
            if calendar_runs_on(cal, day_str):
                # Get update for this trip+day
                upd = updates.get((trip['id'], day_str))
                delay = None
                cancelled = False
                if upd is not None:
                    if upd['delay'] is None:
                        cancelled = True
                    else:
                        delay = upd['delay']
                
                for off in dep_offsets:
                    planned_dt = datetime(d.year, d.month, d.day) + timedelta(minutes=off)
                    if cancelled:
                        expected_dt = None
                        check_dt = planned_dt
                    elif delay is not None and delay > 0:
                        expected_dt = planned_dt + timedelta(minutes=delay)
                        check_dt = expected_dt
                    else:
                        expected_dt = planned_dt
                        check_dt = planned_dt
                    
                    if check_dt > now_dt and check_dt <= board_end:
                        # Format planned and expected as clock times HH:MM
                        def fmt_clock(dt):
                            if dt is None:
                                return None
                            return dt.strftime("%H:%M")
                        
                        all_departures.append({
                            'line': trip['line'],
                            'trip': trip['id'],
                            'day': day_str,
                            'planned': fmt_clock(planned_dt),
                            'expected': fmt_clock(expected_dt),
                            '_planned_dt': planned_dt,
                            '_cancelled': cancelled,
                        })
            d += timedelta(days=1)
    
    # Sort: by planned_dt, then line, then trip id, then service day
    all_departures.sort(key=lambda x: (x['_planned_dt'], x['line'], x['trip'], x['day']))
    
    # Apply per_line limit: keep first per_line non-cancelled per line, all cancelled
    line_counts = {}
    result = []
    for dep in all_departures:
        line = dep['line']
        if dep['_cancelled']:
            result.append(dep)
        else:
            cnt = line_counts.get(line, 0)
            if cnt < per_line:
                line_counts[line] = cnt + 1
                result.append(dep)
    
    # Re-sort result (cancelled ones mixed in original order)
    result.sort(key=lambda x: (x['_planned_dt'], x['line'], x['trip'], x['day']))
    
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
