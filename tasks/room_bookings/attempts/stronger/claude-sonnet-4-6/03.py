def solve(data):
    from datetime import date, time, datetime, timedelta
    import json
    
    def parse_date(s):
        return date.fromisoformat(s)
    
    def parse_time(s):
        h, m = s.split(':')
        return int(h) * 60 + int(m)  # minutes from midnight
    
    def fmt_date(d):
        return d.isoformat()
    
    def fmt_time(mins):
        return f"{mins//60:02d}:{mins%60:02d}"
    
    period_from = parse_date(data['from'])
    period_to = parse_date(data['to'])
    closed_days = set(parse_date(d) for d in data['closed'])
    
    rooms = {r['name']: r['gap'] for r in data['rooms']}
    
    # For each series, generate bookings
    # A booking: (series_id, series_date, actual_date, actual_start_mins, minutes, room, priority, series_index, moved)
    
    all_bookings = []
    
    for s_idx, series in enumerate(data['series']):
        sid = series['id']
        room = series['room']
        priority = series['priority']
        first = parse_date(series['first'])
        repeat = series['repeat']
        every = series['every']
        weekdays = series['weekdays']  # 1=Mon..7=Sun
        times_limit = series['times']
        stop = parse_date(series['stop']) if series['stop'] else None
        start_mins = parse_time(series['start'])
        minutes = series['minutes']
        skip_dates = set(parse_date(d) for d in series['skip'])
        moves = {parse_date(m['date']): (parse_date(m['to_date']), parse_time(m['to_start'])) for m in series['moves']}
        
        # Generate series dates
        series_dates = []
        
        if repeat == 'weekly':
            # Find the Monday of the week containing 'first'
            first_weekday = first.isoweekday()  # 1=Mon, 7=Sun
            week_monday = first - timedelta(days=first_weekday - 1)
            
            # Generate weeks: week_monday, week_monday + 7*every, ...
            # For each week, generate dates for weekdays in weekdays
            # Only include dates >= first
            # Stop when we exceed reasonable range (period_to + some buffer, or stop date)
            
            # We need enough dates to count 'times' if given
            # Max dates we might need: times_limit or large number
            max_dates = times_limit if times_limit else 10000
            
            count = 0
            w = week_monday
            # We need to bound our search
            # The latest possible date we care about: period_to or stop
            # But we need to count 'times' from earliest date
            # Search up to 1000 days past period_to to be safe with times counting
            search_end = period_to + timedelta(days=1000)
            if stop:
                search_end = min(search_end, stop - timedelta(days=1))
            
            while count < max_dates:
                for wd in sorted(weekdays):
                    d = w + timedelta(days=wd - 1)
                    if d < first:
                        continue
                    if stop and d >= stop:
                        continue
                    series_dates.append(d)
                    count += 1
                    if count >= max_dates:
                        break
                w += timedelta(weeks=every)
                # Break if week is way past what we need
                if w > search_end + timedelta(days=7):
                    break
            
        else:  # monthly
            # Date is day-of-month of first, every 'every' months
            day_of_month = first.day
            # Start from first's month
            year = first.year
            month = first.month
            
            max_dates = times_limit if times_limit else 10000
            count = 0
            search_end = period_to + timedelta(days=1000)
            
            while count < max_dates:
                # Try to make a date in this year/month with day_of_month
                import calendar
                max_day = calendar.monthrange(year, month)[1]
                if day_of_month <= max_day:
                    d = date(year, month, day_of_month)
                    if d >= first:
                        if stop and d >= stop:
                            break
                        series_dates.append(d)
                        count += 1
                # Advance by 'every' months
                month += every
                while month > 12:
                    month -= 12
                    year += 1
                if date(year, month, 1) > search_end:
                    break
        
        # Now create bookings from series_dates
        for s_date in series_dates:
            # Check if skipped
            if s_date in skip_dates:
                continue
            
            moved = False
            if s_date in moves:
                actual_date, actual_start = moves[s_date]
                moved = True
            else:
                actual_date = s_date
                actual_start = start_mins
            
            # Filter: drop if outside period or closed
            if actual_date < period_from or actual_date > period_to:
                continue
            if actual_date in closed_days:
                continue
            
            all_bookings.append({
                'series_id': sid,
                'series_date': s_date,
                'actual_date': actual_date,
                'actual_start': actual_start,
                'minutes': minutes,
                'room': room,
                'priority': priority,
                'series_index': s_idx,
                'moved': moved,
            })
    
    # Sort bookings by consideration order:
    # 1. Higher priority first (descending)
    # 2. Not moved before moved
    # 3. Series index (ascending)
    # 4. Series date (ascending)
    
    consideration_order = sorted(all_bookings, key=lambda b: (
        -b['priority'],
        1 if b['moved'] else 0,
        b['series_index'],
        b['series_date'],
    ))
    
    # Process bookings to determine grants
    # For each room, track granted bookings as (start_abs, end_abs) in absolute minutes
    # start_abs = date_offset_minutes + actual_start
    # We'll use minutes from some epoch
    
    epoch = period_from
    
    def booking_interval(b):
        day_offset = (b['actual_date'] - epoch).days
        start_abs = day_offset * 24 * 60 + b['actual_start']
        end_abs = start_abs + b['minutes']
        return start_abs, end_abs
    
    granted_by_room = {}  # room -> list of (start_abs, end_abs, series_id)
    
    results = []
    
    for b in consideration_order:
        room = b['room']
        gap = rooms[room]
        start_abs, end_abs = booking_interval(b)
        
        granted_list = granted_by_room.get(room, [])
        
        clash_with = None
        earliest_clash_start = None
        
        for (gs, ge, gsid) in granted_list:
            # Check clash: overlap or fewer than gap minutes between
            # They clash if: not (end_abs + gap <= gs or ge + gap <= start_abs)
            if not (end_abs + gap <= gs or ge + gap <= start_abs):
                # Clash
                if earliest_clash_start is None or gs < earliest_clash_start:
                    earliest_clash_start = gs
                    clash_with = gsid
        
        if clash_with is None:
            # Granted
            if room not in granted_by_room:
                granted_by_room[room] = []
            granted_by_room[room].append((start_abs, end_abs, b['series_id']))
            results.append({
                'booking': b,
                'granted': True,
                'blocked_by': None,
            })
        else:
            results.append({
                'booking': b,
                'granted': False,
                'blocked_by': clash_with,
            })
    
    # Now sort output by date, start, room, then consideration order
    # We need to preserve consideration order for ties
    consideration_index = {id(b): i for i, b in enumerate(consideration_order)}
    
    results.sort(key=lambda r: (
        r['booking']['actual_date'],
        r['booking']['actual_start'],
        r['booking']['room'],
        consideration_index[id(r['booking'])],
    ))
    
    output = []
    for r in results:
        b = r['booking']
        output.append({
            'date': fmt_date(b['actual_date']),
            'start': fmt_time(b['actual_start']),
            'room': b['room'],
            'series': b['series_id'],
            'granted': r['granted'],
            'blocked_by': r['blocked_by'],
        })
    
    return output
