def solve(data):
    from datetime import date, timedelta, datetime, time
    import json
    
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
    
    rooms = {r['name']: r['gap'] for r in data['rooms']}
    
    # Generate series dates
    def get_series_dates(s):
        first = parse_date(s['first'])
        every = s['every']
        repeat = s['repeat']
        times_limit = s['times']
        stop = parse_date(s['stop']) if s['stop'] else None
        weekdays = s.get('weekdays', [])
        
        dates = []
        
        if repeat == 'weekly':
            # Find the Monday of the week containing 'first'
            first_weekday = first.isoweekday()  # 1=Mon, 7=Sun
            week_monday = first - timedelta(days=first_weekday - 1)
            
            # Generate dates: for each week (every `every` weeks from week_monday)
            # collect dates on weekdays in weekdays, that are >= first
            # We need to generate enough dates
            # Max period is ~1000 days + some buffer
            
            week = week_monday
            # We need to stop when we've exceeded reasonable bounds
            # times can be up to 200, every up to 12 weeks
            # so max span = 200 * 12 * 7 = 16800 days from first
            max_dates = (times_limit if times_limit else 200) + 10
            max_span = max(16800, 2000)
            
            while True:
                # Generate dates in this week that are on weekdays
                for wd in sorted(weekdays):
                    d = week + timedelta(days=wd - 1)
                    if d < first:
                        continue
                    if stop and d >= stop:
                        continue
                    dates.append(d)
                
                week += timedelta(weeks=every)
                
                if dates and (week - week_monday).days > max_span:
                    break
                if times_limit and len(dates) >= times_limit + 50:
                    break
        
        elif repeat == 'monthly':
            day_of_month = first.day
            # Start from first's month
            year = first.year
            month = first.month
            
            import calendar
            max_span_months = (times_limit if times_limit else 200) * every + 10
            
            for _ in range(max_span_months + 10):
                # Try to create date with day_of_month in (year, month)
                try:
                    d = date(year, month, day_of_month)
                    if d >= first:
                        if stop and d >= stop:
                            pass
                        else:
                            dates.append(d)
                except ValueError:
                    pass  # Month doesn't have that day
                
                # Advance by every months
                month += every
                while month > 12:
                    month -= 12
                    year += 1
                
                if times_limit and len(dates) >= times_limit + 10:
                    break
                if len(dates) > 500:
                    break
        
        # Apply times limit
        if times_limit is not None:
            dates = dates[:times_limit]
        
        return dates
    
    # Process each series to get bookings
    all_bookings = []
    
    for series_idx, s in enumerate(data['series']):
        sid = s['id']
        room = s['room']
        priority = s['priority']
        start_min = parse_time(s['start'])
        minutes = s['minutes']
        skip_dates = set(parse_date(d) for d in s.get('skip', []))
        moves_dict = {}
        for mv in s.get('moves', []):
            mv_date = parse_date(mv['date'])
            moves_dict[mv_date] = {
                'to_date': parse_date(mv['to_date']),
                'to_start': parse_time(mv['to_start'])
            }
        
        series_dates = get_series_dates(s)
        
        for date_idx, sd in enumerate(series_dates):
            # Check if skipped
            is_skipped = sd in skip_dates
            is_moved = sd in moves_dict
            
            if is_skipped:
                continue
            
            if is_moved:
                mv = moves_dict[sd]
                booking_date = mv['to_date']
                booking_start = mv['to_start']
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
                'end': booking_start + minutes,  # can exceed 1440, that's ok
                'room': room,
                'series': sid,
                'priority': priority,
                'moved': moved,
                'series_idx': series_idx,
                'series_date': sd,  # original series date (for ordering within series)
                'date_idx': date_idx,
                'minutes': minutes,
                'granted': False,
                'blocked_by': None,
            })
    
    # Sort for consideration order:
    # 1. Higher priority first (descending)
    # 2. Not moved before moved
    # 3. Series index (ascending)
    # 4. Series date (ascending)
    
    consideration_order = sorted(
        range(len(all_bookings)),
        key=lambda i: (
            -all_bookings[i]['priority'],
            1 if all_bookings[i]['moved'] else 0,
            all_bookings[i]['series_idx'],
            all_bookings[i]['series_date'],
        )
    )
    
    # Process bookings in consideration order
    # For each room, track granted bookings
    granted_by_room = {r: [] for r in rooms}
    
    for idx in consideration_order:
        b = all_bookings[idx]
        room = b['room']
        gap = rooms[room]
        
        # Check clash with all granted bookings in same room
        clash_with = None
        clash_start = None
        
        b_start = b['start']
        b_end = b['end']
        # Convert to absolute minutes using date
        b_day_offset = (b['date'] - period_from).days
        b_abs_start = b_day_offset * 1440 + b_start
        b_abs_end = b_day_offset * 1440 + b_end
        
        for g_idx in granted_by_room[room]:
            g = all_bookings[g_idx]
            g_day_offset = (g['date'] - period_from).days
            g_abs_start = g_day_offset * 1440 + g['start']
            g_abs_end = g_day_offset * 1440 + g['end']
            
            # Clash if they overlap or gap between them is < gap minutes
            # No clash if: b ends before g starts with enough gap, or g ends before b starts with enough gap
            # Clash if: b_abs_start < g_abs_end + gap AND g_abs_start < b_abs_end + gap
            if b_abs_start < g_abs_end + gap and g_abs_start < b_abs_end + gap:
                # Clash!
                if clash_with is None or g_abs_start < clash_start:
                    clash_with = g
                    clash_start = g_abs_start
        
        if clash_with is None:
            b['granted'] = True
            b['blocked_by'] = None
            granted_by_room[room].append(idx)
        else:
            b['granted'] = False
            b['blocked_by'] = clash_with['series']
    
    # Sort output by date, start, room alphabetically, then consideration order
    consideration_rank = {idx: rank for rank, idx in enumerate(consideration_order)}
    
    output_order = sorted(
        range(len(all_bookings)),
        key=lambda i: (
            all_bookings[i]['date'],
            all_bookings[i]['start'],
            all_bookings[i]['room'],
            consideration_rank[i],
        )
    )
    
    result = []
    for i in output_order:
        b = all_bookings[i]
        result.append({
            'date': fmt_date(b['date']),
            'start': fmt_time(b['start']),
            'room': b['room'],
            'series': b['series'],
            'granted': b['granted'],
            'blocked_by': b['blocked_by'],
        })
    
    return result
