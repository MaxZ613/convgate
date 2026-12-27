def solve(data):
    from datetime import date, time, timedelta, datetime
    import re
    
    def parse_date(s):
        return date.fromisoformat(s)
    
    def parse_time(s):
        h, m = map(int, s.split(':'))
        return h * 60 + m  # minutes from midnight
    
    def fmt_date(d):
        return d.isoformat()
    
    def fmt_time(minutes):
        return f"{minutes // 60:02d}:{minutes % 60:02d}"
    
    period_from = parse_date(data['from'])
    period_to = parse_date(data['to'])
    closed_days = set(parse_date(d) for d in data['closed'])
    
    rooms = {r['name']: r for r in data['rooms']}
    
    # Generate all bookings
    all_bookings = []
    
    for series_idx, series in enumerate(data['series']):
        sid = series['id']
        room_name = series['room']
        gap = rooms[room_name]['gap']
        priority = series['priority']
        first = parse_date(series['first'])
        repeat = series['repeat']
        every = series['every']
        weekdays = series['weekdays']  # 1=Mon..7=Sun
        times_limit = series['times']
        stop = parse_date(series['stop']) if series['stop'] else None
        start_min = parse_time(series['start'])
        minutes = series['minutes']
        skip_set = set(parse_date(d) for d in series['skip'])
        moves = {parse_date(m['date']): m for m in series['moves']}
        
        # Generate series dates
        series_dates = []
        
        if repeat == 'weekly':
            # Find the Monday of the week containing 'first'
            first_weekday = first.isoweekday()  # 1=Mon..7=Sun
            week_monday = first - timedelta(days=first_weekday - 1)
            
            # Maximum date to consider - period_to + some buffer for moves, but we need all series dates
            # We need dates up to when times_limit is reached or stop
            # Generate dates until we have enough or exceed reasonable bounds
            
            count = 0
            week = week_monday
            # We'll iterate weeks
            max_date = period_to + timedelta(days=1500)  # generous upper bound
            
            done = False
            while not done:
                if week > max_date:
                    break
                for wd in sorted(weekdays):
                    d = week + timedelta(days=wd - 1)
                    if d < first:
                        continue
                    if stop and d >= stop:
                        done = True
                        break
                    series_dates.append(d)
                    count += 1
                    if times_limit and count >= times_limit:
                        done = True
                        break
                if not done:
                    week += timedelta(weeks=every)
        
        else:  # monthly
            day_of_month = first.day
            count = 0
            # Start from first's month
            year = first.year
            month = first.month
            max_date = period_to + timedelta(days=1500)
            
            done = False
            while not done:
                try:
                    d = date(year, month, day_of_month)
                    if d >= first:
                        if stop and d >= stop:
                            done = True
                        else:
                            series_dates.append(d)
                            count += 1
                            if times_limit and count >= times_limit:
                                done = True
                except ValueError:
                    pass  # day doesn't exist in this month
                
                if done:
                    break
                if date(year, month, 1) > max_date:
                    break
                month += every
                while month > 12:
                    month -= 12
                    year += 1
        
        # Create bookings for each series date
        for sd in series_dates:
            is_skipped = sd in skip_set
            is_moved = sd in moves and not is_skipped
            
            if is_skipped:
                continue
            
            if is_moved:
                mv = moves[sd]
                booking_date = parse_date(mv['to_date'])
                booking_start = parse_time(mv['to_start'])
                moved = True
            else:
                booking_date = sd
                booking_start = start_min
                moved = False
            
            # Check if booking day is in period and not closed
            if booking_date < period_from or booking_date > period_to:
                continue
            if booking_date in closed_days:
                continue
            
            all_bookings.append({
                'date': booking_date,
                'start': booking_start,
                'room': room_name,
                'series': sid,
                'series_idx': series_idx,
                'priority': priority,
                'moved': moved,
                'series_date': sd,
                'minutes': minutes,
                'gap': gap,
            })
    
    # Sort by consideration order: priority desc, not-moved before moved, series order, series date
    all_bookings.sort(key=lambda b: (
        -b['priority'],
        1 if b['moved'] else 0,
        b['series_idx'],
        b['series_date'],
    ))
    
    # Grant/refuse bookings
    granted_bookings = []  # list of granted booking dicts
    results = []
    
    for booking in all_bookings:
        room_name = booking['room']
        gap = booking['gap']
        b_start = booking['date'].toordinal() * 1440 + booking['start']
        b_end = b_start + booking['minutes']
        
        clashed_with = None
        earliest_clash_start = None
        
        for gb in granted_bookings:
            if gb['room'] != room_name:
                continue
            g_start = gb['date'].toordinal() * 1440 + gb['start']
            g_end = g_start + gb['minutes']
            
            # Check clash: overlap or fewer than gap minutes between
            # They clash if: b_start < g_end + gap and g_start < b_end + gap
            if b_start < g_end + gap and g_start < b_end + gap:
                # clash!
                if clashed_with is None or g_start < earliest_clash_start:
                    clashed_with = gb['series']
                    earliest_clash_start = g_start
        
        granted = clashed_with is None
        if granted:
            granted_bookings.append(booking)
        
        results.append({
            'booking': booking,
            'granted': granted,
            'blocked_by': clashed_with,
        })
    
    # Sort output: by date, start, room alphabetically, then consideration order
    # We need to preserve consideration order for ties
    for i, r in enumerate(results):
        r['consider_order'] = i
    
    results.sort(key=lambda r: (
        r['booking']['date'],
        r['booking']['start'],
        r['booking']['room'],
        r['consider_order'],
    ))
    
    output = []
    for r in results:
        b = r['booking']
        output.append({
            'date': fmt_date(b['date']),
            'start': fmt_time(b['start']),
            'room': b['room'],
            'series': b['series'],
            'granted': r['granted'],
            'blocked_by': r['blocked_by'],
        })
    
    return output
