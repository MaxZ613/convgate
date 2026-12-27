import json
from datetime import date, datetime, timedelta

def parse_date(s):
    y, m, d = s.split('-')
    return date(int(y), int(m), int(d))

def parse_time(s):
    h, m = s.split(':')
    return int(h) * 60 + int(m)

def fmt_date(d):
    return d.strftime('%Y-%m-%d')

def fmt_time(mins):
    return f"{mins // 60:02d}:{mins % 60:02d}"

def monthly_date(first, every, k):
    # k-th occurrence (0-indexed), month = first.month + every*k
    total_months = (first.year * 12 + (first.month - 1)) + every * k
    y = total_months // 12
    m = total_months % 12 + 1
    d = first.day
    # check valid day in month
    import calendar
    last_day = calendar.monthrange(y, m)[1]
    if d > last_day:
        return None
    return date(y, m, d)

def weekly_dates_gen(first, every, weekdays):
    # calendar week of first: Monday start
    first_monday = first - timedelta(days=first.weekday())  # weekday() Mon=0
    week_idx = 0
    while True:
        week_start = first_monday + timedelta(weeks=every * week_idx)
        for wd in sorted(weekdays):
            d = week_start + timedelta(days=wd - 1)
            if d >= first:
                yield d
        week_idx += 1

def generate_series_dates(s):
    first = parse_date(s['first'])
    stop = parse_date(s['stop']) if s['stop'] else None
    times = s['times']
    repeat = s['repeat']
    every = s['every']
    
    dates = []
    
    if repeat == 'weekly':
        weekdays = s['weekdays']
        gen = weekly_dates_gen(first, every, weekdays)
        count = 0
        # need to collect enough, but weekly can have multiple weekdays per week, must sort overall
        # collect week by week, sort within gathering order is already date order mostly but weekdays within week need sorting
        # the generator already sorts by weekday within week, and weeks increase, so dates are naturally increasing
        for d in gen:
            if stop is not None and d >= stop:
                break
            dates.append(d)
            count += 1
            if times is not None and count >= times:
                break
            if count > 5000:  # safety
                break
    else:  # monthly
        k = 0
        count = 0
        while True:
            d = monthly_date(first, every, k)
            k += 1
            if d is None:
                if k > 20000:
                    break
                continue
            if stop is not None and d >= stop:
                break
            dates.append(d)
            count += 1
            if times is not None and count >= times:
                break
            if k > 20000:
                break
    
    return dates

def solve(data):
    period_from = parse_date(data['from'])
    period_to = parse_date(data['to'])
    closed = set(parse_date(d) for d in data['closed'])
    rooms = data['rooms']
    room_gap = {r['name']: r['gap'] for r in rooms}
    series_list = data['series']
    
    all_bookings = []  # each: dict with info
    
    for series_idx, s in enumerate(series_list):
        sid = s['id']
        room = s['room']
        priority = s['priority']
        start = parse_time(s['start'])
        minutes = s['minutes']
        skip_set = set(parse_date(d) for d in s['skip'])
        moves = {}
        for mv in s['moves']:
            moves[parse_date(mv['date'])] = (parse_date(mv['to_date']), parse_time(mv['to_start']))
        
        series_dates = generate_series_dates(s)
        
        for sdate in series_dates:
            if sdate in skip_set:
                continue
            moved = False
            if sdate in moves:
                to_date, to_start = moves[sdate]
                booking_date = to_date
                booking_start = to_start
                moved = True
            else:
                booking_date = sdate
                booking_start = start
            
            # check period and closed
            if booking_date < period_from or booking_date > period_to:
                continue
            if booking_date in closed:
                continue
            
            booking_end = booking_start + minutes  # in minutes, may exceed 1440, that's fine (next day overrun)
            
            all_bookings.append({
                'series_idx': series_idx,
                'sid': sid,
                'room': room,
                'priority': priority,
                'moved': moved,
                'series_date': sdate,  # for ordering - original date (date moved from) or series date
                'date': booking_date,
                'start': booking_start,
                'end': booking_end,
                'minutes': minutes,
            })
    
    # sort for consideration order:
    # 1. higher priority first
    # 2. not moved before moved
    # 3. series index in series list
    # 4. series date (date moved from), earliest first
    def consideration_key(b):
        return (-b['priority'], b['moved'], b['series_idx'], b['series_date'])
    
    all_bookings.sort(key=consideration_key)
    
    # assign consideration order index
    for i, b in enumerate(all_bookings):
        b['order'] = i
    
    # Now process granting
    # For each room, track granted bookings (with absolute start/end in minutes since period_from, to handle day overruns)
    def abs_minutes(d, mins):
        delta_days = (d - period_from).days
        return delta_days * 1440 + mins
    
    granted_by_room = {}  # room -> list of (abs_start, abs_end, sid, order)
    
    results = []
    
    for b in all_bookings:
        room = b['room']
        gap = room_gap.get(room, 0)
        abs_start = abs_minutes(b['date'], b['start'])
        abs_end = abs_start + b['minutes']
        
        if room not in granted_by_room:
            granted_by_room[room] = []
        
        clashes = []
        for (gs, ge, gsid, gorder) in granted_by_room[room]:
            # clash if overlap or gap violated
            # no clash if abs_start >= ge + gap AND gs >= abs_end + gap (one of these separations holds)
            if abs_start >= ge + gap or gs >= abs_end + gap:
                continue
            else:
                clashes.append((gs, gsid))
        
        if not clashes:
            granted_by_room[room].append((abs_start, abs_end, b['sid'], b['order']))
            b['granted'] = True
            b['blocked_by'] = None
        else:
            # earliest starting granted booking among clashes
            clashes.sort(key=lambda x: x[0])
            b['granted'] = False
            b['blocked_by'] = clashes[0][1]
        
        results.append(b)
    
    # Now sort output: by date, start, room, then by consideration order (as tiebreak)
    results.sort(key=lambda b: (b['date'], b['start'], b['room'], b['order']))
    
    output = []
    for b in results:
        output.append({
            'date': fmt_date(b['date']),
            'start': fmt_time(b['start']),
            'room': b['room'],
            'series': b['sid'],
            'granted': b['granted'],
            'blocked_by': b['blocked_by'],
        })
    
    return output
