def solve(data):
    from datetime import date, time, timedelta, datetime
    
    def parse_date(s):
        return date.fromisoformat(s)
    
    def parse_time(s):
        h, m = s.split(':')
        return int(h) * 60 + int(m)  # minutes from midnight
    
    def fmt_date(d):
        return d.isoformat()
    
    def fmt_time(minutes):
        return f"{minutes // 60:02d}:{minutes % 60:02d}"
    
    period_from = parse_date(data['from'])
    period_to = parse_date(data['to'])
    closed_days = set(parse_date(d) for d in data['closed'])
    
    rooms = {r['name']: r['gap'] for r in data['rooms']}
    
    # Generate dates for a series
    def gen_series_dates(s):
        first = parse_date(s['first'])
        repeat = s['repeat']
        every = s['every']
        weekdays = s['weekdays']  # 1-7
        stop = parse_date(s['stop']) if s['stop'] else None
        times_limit = s['times']
        
        dates = []
        count = 0
        
        if repeat == 'weekly':
            # Find the Monday of the week containing 'first'
            first_weekday = first.isoweekday()  # 1=Mon, 7=Sun
            week_monday = first - timedelta(days=first_weekday - 1)
            
            week = week_monday
            while True:
                # Generate dates for this week
                week_dates = []
                for wd in sorted(weekdays):
                    d = week + timedelta(days=wd - 1)
                    if d >= first:
                        week_dates.append(d)
                
                for d in week_dates:
                    if stop and d >= stop:
                        return dates
                    if times_limit is not None and count >= times_limit:
                        return dates
                    dates.append(d)
                    count += 1
                
                # Check if we can stop early (optimization)
                if stop is None and times_limit is None:
                    # Need some bound - use period + moves consideration
                    # We'll stop when week is far past period_to
                    if week > period_to + timedelta(days=1500):
                        return dates
                
                week += timedelta(weeks=every)
                
                # Early termination if past any reasonable bound
                if times_limit is None and stop is None:
                    if week > period_to + timedelta(days=1500):
                        return dates
                if stop and week >= stop + timedelta(days=7):
                    return dates
                    
        elif repeat == 'monthly':
            day_of_month = first.day
            # Start from first's month
            year, month = first.year, first.month
            
            while True:
                try:
                    d = date(year, month, day_of_month)
                    if d >= first:
                        if stop and d >= stop:
                            return dates
                        if times_limit is not None and count >= times_limit:
                            return dates
                        dates.append(d)
                        count += 1
                except ValueError:
                    pass  # Month has no such day
                
                # Advance by every months
                month += every
                while month > 12:
                    month -= 12
                    year += 1
                
                if times_limit is None and stop is None:
                    if date(year, month, 1) > period_to + timedelta(days=1500):
                        return dates
                if stop and date(year, month, 1) > stop + timedelta(days=400):
                    return dates
        
        return dates
    
    # Process each series
    all_bookings = []
    
    for series_idx, s in enumerate(data['series']):
        sid = s['id']
        room = s['room']
        priority = s['priority']
        start_time = parse_time(s['start'])
        minutes = s['minutes']
        skip_set = set(parse_date(d) for d in s['skip'])
        moves = {parse_date(m['date']): m for m in s['moves']}
        
        series_dates = gen_series_dates(s)
        
        for series_date in series_dates:
            # Check if skipped
            if series_date in skip_set:
                continue
            
            # Check if moved
            moved = False
            booking_date = series_date
            booking_start = start_time
            
            if series_date in moves:
                mv = moves[series_date]
                moved = True
                booking_date = parse_date(mv['to_date'])
                booking_start = parse_time(mv['to_start'])
            
            # Check if booking day is in period and not closed
            if booking_date < period_from or booking_date > period_to:
                continue
            if booking_date in closed_days:
                continue
            
            all_bookings.append({
                'date': booking_date,
                'start': booking_start,
                'room': room,
                'series_id': sid,
                'series_idx': series_idx,
                'series_date': series_date,
                'minutes': minutes,
                'priority': priority,
                'moved': moved,
            })
    
    # Sort bookings for consideration order:
    # 1. Higher priority first (descending)
    # 2. Not moved before moved
    # 3. Series index (ascending)
    # 4. Series date (ascending)
    def consideration_key(b):
        return (-b['priority'], 1 if b['moved'] else 0, b['series_idx'], b['series_date'])
    
    all_bookings.sort(key=consideration_key)
    
    # Grant/refuse bookings
    # For each room, track granted bookings as (start_minutes_abs, end_minutes_abs)
    # where abs = minutes from some epoch (we use days * 1440 + time)
    
    def booking_interval(b):
        day_offset = (b['date'] - date(2000, 1, 1)).days
        start_abs = day_offset * 1440 + b['start']
        end_abs = start_abs + b['minutes']
        return start_abs, end_abs
    
    # granted_bookings_by_room: list of (start_abs, end_abs, series_id)
    granted_by_room = {r: [] for r in rooms}
    
    results = []
    
    for b in all_bookings:
        room = b['room']
        gap = rooms[room]
        s_abs, e_abs = booking_interval(b)
        
        granted = True
        blocked_by = None
        earliest_clash_start = None
        
        for (gs, ge, gsid) in granted_by_room[room]:
            # Clash if intervals overlap or gap < required
            # They clash if: not (e_abs + gap <= gs or ge + gap <= s_abs)
            if not (e_abs + gap <= gs or ge + gap <= s_abs):
                # Clash!
                if blocked_by is None or gs < earliest_clash_start:
                    blocked_by = gsid
                    earliest_clash_start = gs
                granted = False
        
        if granted:
            granted_by_room[room].append((s_abs, e_abs, b['series_id']))
            blocked_by = None
        
        results.append({
            'date': fmt_date(b['date']),
            'start': fmt_time(b['start']),
            'room': room,
            'series': b['series_id'],
            'granted': granted,
            'blocked_by': blocked_by,
            '_date': b['date'],
            '_start': b['start'],
            '_consider_order': len(results),
        })
    
    # Sort output by date, start, room, then consideration order
    results.sort(key=lambda x: (x['_date'], x['_start'], x['room'], x['_consider_order']))
    
    # Remove internal keys
    output = []
    for r in results:
        output.append({
            'date': r['date'],
            'start': r['start'],
            'room': r['room'],
            'series': r['series'],
            'granted': r['granted'],
            'blocked_by': r['blocked_by'],
        })
    
    return output
