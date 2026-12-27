def solve(data):
    from datetime import date, time, datetime, timedelta
    import json
    
    def parse_date(s):
        return date.fromisoformat(s)
    
    def parse_time(s):
        h, m = map(int, s.split(':'))
        return h * 60 + m  # minutes from midnight
    
    def fmt_date(d):
        return d.isoformat()
    
    def fmt_time(t):
        return f"{t // 60:02d}:{t % 60:02d}"
    
    period_from = parse_date(data['from'])
    period_to = parse_date(data['to'])
    closed_set = set(parse_date(d) for d in data['closed'])
    
    rooms = {r['name']: r['gap'] for r in data['rooms']}
    
    # Generate series dates
    def get_series_dates(s):
        first = parse_date(s['first'])
        every = s['every']
        repeat = s['repeat']
        stop = parse_date(s['stop']) if s['stop'] else None
        times = s['times']
        weekdays = s['weekdays']  # 1=Mon..7=Sun
        
        dates = []
        
        if repeat == 'weekly':
            # Find the Monday of the week containing first
            week_monday = first - timedelta(days=first.weekday())  # weekday() 0=Mon
            
            count = 0
            week = week_monday
            # We need to iterate weeks
            # Max dates: times up to 200, period up to 1000 days apart
            # Iterate enough weeks
            max_iter = 10000
            iter_count = 0
            while iter_count < max_iter:
                iter_count += 1
                for wd in sorted(weekdays):
                    d = week + timedelta(days=wd - 1)  # wd 1=Mon
                    if d < first:
                        continue
                    if stop and d >= stop:
                        continue
                    dates.append(d)
                    count += 1
                    if times and count >= times:
                        return dates
                # Check if we should stop (optimization)
                week += timedelta(weeks=every)
                # Stop if week is way past any relevant date
                if stop and week > stop + timedelta(days=7):
                    break
                if not stop and not times:
                    # Need to generate enough - go up to 1000 days past period_to
                    if week > period_to + timedelta(days=1000):
                        break
                if times and count >= times:
                    break
        
        elif repeat == 'monthly':
            day_of_month = first.day
            # Start from first's month
            year = first.year
            month = first.month
            count = 0
            max_iter = 10000
            iter_count = 0
            while iter_count < max_iter:
                iter_count += 1
                try:
                    d = date(year, month, day_of_month)
                    if d >= first:
                        if stop and d >= stop:
                            pass
                        else:
                            dates.append(d)
                            count += 1
                            if times and count >= times:
                                return dates
                except ValueError:
                    pass  # Month doesn't have that day
                # Advance by every months
                month += every
                while month > 12:
                    month -= 12
                    year += 1
                # Stop condition
                if stop:
                    try:
                        check = date(year, month, 1)
                        if check > stop + timedelta(days=31):
                            break
                    except:
                        break
                else:
                    try:
                        check = date(year, month, 1)
                        if check > period_to + timedelta(days=1000):
                            break
                    except:
                        break
        
        return dates
    
    # For each series, generate bookings
    all_bookings = []
    
    for series_idx, s in enumerate(data['series']):
        sid = s['id']
        room = s['room']
        priority = s['priority']
        start_min = parse_time(s['start'])
        minutes = s['minutes']
        skip_set = set(parse_date(d) for d in s['skip'])
        moves = {parse_date(m['date']): m for m in s['moves']}
        
        series_dates = get_series_dates(s)
        series_date_set = set(series_dates)
        
        for sd in series_dates:
            # Check if skipped (skip takes priority over moves)
            if sd in skip_set:
                continue
            
            moved = False
            if sd in moves:
                mv = moves[sd]
                bk_date = parse_date(mv['to_date'])
                bk_start = parse_time(mv['to_start'])
                moved = True
            else:
                bk_date = sd
                bk_start = start_min
            
            # Check if booking's day is in period and not closed
            if bk_date < period_from or bk_date > period_to:
                continue
            if bk_date in closed_set:
                continue
            
            all_bookings.append({
                'date': bk_date,
                'start': bk_start,
                'end': bk_start + minutes,  # can exceed 1440 (next day)
                'room': room,
                'series': sid,
                'series_idx': series_idx,
                'priority': priority,
                'moved': moved,
                'series_date': sd,  # original series date (for ordering)
            })
    
    # Sort for consideration order:
    # 1. Higher priority first (descending)
    # 2. Not moved before moved
    # 3. Series index (ascending)
    # 4. Series date (ascending)
    consideration_order = sorted(all_bookings, key=lambda b: (
        -b['priority'],
        1 if b['moved'] else 0,
        b['series_idx'],
        b['series_date'],
    ))
    
    # Grant/refuse bookings
    # For each room, track granted bookings (start, end)
    granted_by_room = {r: [] for r in rooms}
    
    results = []
    
    for bk in consideration_order:
        room = bk['room']
        gap = rooms[room]
        bk_start = bk['start']
        bk_end = bk['end']
        
        # Check clashes with granted bookings in same room
        clashes = []
        for gb in granted_by_room[room]:
            # Clash if overlap or gap < required
            # They clash if: not (bk_end + gap <= gb['start'] or gb['end'] + gap <= bk_start)
            if not (bk_end + gap <= gb['start'] or gb['end'] + gap <= bk_start):
                clashes.append(gb)
        
        if not clashes:
            bk['granted'] = True
            bk['blocked_by'] = None
            granted_by_room[room].append(bk)
        else:
            bk['granted'] = False
            # Find earliest starting clash
            earliest = min(clashes, key=lambda g: (g['date'], g['start']))
            bk['blocked_by'] = earliest['series']
        
        results.append(bk)
    
    # Sort output: by date, start, room alphabetically, then consideration order
    # consideration order index
    consideration_idx = {id(bk): i for i, bk in enumerate(consideration_order)}
    
    results_sorted = sorted(results, key=lambda b: (
        b['date'],
        b['start'],
        b['room'],
        consideration_idx[id(b)],
    ))
    
    output = []
    for bk in results_sorted:
        output.append({
            'date': fmt_date(bk['date']),
            'start': fmt_time(bk['start']),
            'room': bk['room'],
            'series': bk['series'],
            'granted': bk['granted'],
            'blocked_by': bk['blocked_by'],
        })
    
    return output
