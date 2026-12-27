import json
from datetime import date, time, timedelta, datetime

def parse_date(s):
    y, m, d = map(int, s.split('-'))
    return date(y, m, d)

def parse_time(s):
    h, m = map(int, s.split(':'))
    return time(h, m)

def solve(data):
    period_from = parse_date(data['from'])
    period_to = parse_date(data['to'])
    closed = set(parse_date(s) for s in data['closed'])
    rooms = {r['name']: r for r in data['rooms']}

    all_bookings = []  # each: dict with info for processing

    for series_idx, s in enumerate(data['series']):
        sid = s['id']
        room = s['room']
        priority = s['priority']
        first = parse_date(s['first'])
        repeat = s['repeat']
        every = s['every']
        weekdays = set(s['weekdays'])
        times_limit = s['times']
        stop = parse_date(s['stop']) if s['stop'] else None
        start_t = parse_time(s['start'])
        minutes = s['minutes']
        skip = set(parse_date(x) for x in s['skip'])
        moves = {parse_date(m['date']): m for m in s['moves']}

        # Generate series dates
        series_dates = []

        if repeat == 'weekly':
            # calendar week of first: Monday of that week
            first_monday = first - timedelta(days=first.weekday())  # weekday(): Mon=0
            week_idx = 0
            # We need to go week by week, every `every`-th week starting from first_monday
            # For each such week, generate dates on weekdays that are >= first (for first week) but actually only in week holding first
            # "Days before first are not dates of the series" - applies overall
            count = 0
            cur_week_monday = first_monday
            while True:
                if times_limit is not None and count >= times_limit:
                    break
                if stop is not None and cur_week_monday > stop:
                    # might still have earlier days in this week before stop, but if monday > stop, all days in week are > stop too
                    break
                # generate days for this week on weekdays (1=Mon..7=Sun)
                week_days = []
                for wd in sorted(weekdays):
                    day = cur_week_monday + timedelta(days=wd-1)
                    week_days.append(day)
                week_days.sort()
                for day in week_days:
                    if day < first:
                        continue
                    if stop is not None and day >= stop:
                        continue
                    if times_limit is not None and count >= times_limit:
                        break
                    series_dates.append(day)
                    count += 1
                cur_week_monday += timedelta(weeks=every)
                # safety: if this week is way beyond any reasonable range, and we're not limited by times or stop forever
                if stop is None and times_limit is None:
                    # shouldn't happen per constraints but guard
                    if cur_week_monday > period_to + timedelta(days=3650):
                        break
                if stop is None and times_limit is not None:
                    pass
                # Also break if we've gone way past period_to and stop is None (no times limit needed since infinite loop risk)
                # But per problem constraints, if times is None and stop is None... that's allowed actually? Let's guard against infinite loop
                if cur_week_monday > period_to + timedelta(days=3650):
                    break

        else:  # monthly
            # day of month = first.day, month of first, every `every`-th month after
            target_day = first.day
            y, m = first.year, first.month
            count = 0
            month_offset = 0
            while True:
                if times_limit is not None and count >= times_limit:
                    break
                # compute year/month for this offset
                total_month = (m - 1) + month_offset * every
                cur_year = y + total_month // 12
                cur_month = total_month % 12 + 1
                # check if day exists
                import calendar
                last_day = calendar.monthrange(cur_year, cur_month)[1]
                if target_day <= last_day:
                    day = date(cur_year, cur_month, target_day)
                    if day >= first:
                        if stop is not None and day >= stop:
                            break
                        series_dates.append(day)
                        count += 1
                else:
                    day = None

                month_offset += 1
                # safety break
                if cur_year > period_to.year + 300:
                    break
                if stop is None and times_limit is None:
                    if cur_year > period_to.year + 300:
                        break

        # Now process each series date: skip or move
        for sd in series_dates:
            if sd in skip and sd not in moves:
                continue
            if sd in moves:
                mv = moves[sd]
                if sd in skip:
                    continue
                to_date = parse_date(mv['to_date'])
                to_start = parse_time(mv['to_start'])
                booking_date = to_date
                booking_start = to_start
                moved = True
            else:
                booking_date = sd
                booking_start = start_t
                moved = False

            # filter by period and closed
            if booking_date < period_from or booking_date > period_to:
                continue
            if booking_date in closed:
                continue

            all_bookings.append({
                'series_id': sid,
                'series_idx': series_idx,
                'priority': priority,
                'moved': moved,
                'series_date': sd,  # for ordering within series
                'date': booking_date,
                'start': booking_start,
                'minutes': minutes,
                'room': room,
            })

    # Order bookings for consideration:
    # 1. higher priority first (so sort key: -priority)
    # 2. not moved before moved (so moved=False first -> key: moved (False=0 first))
    # 3. series_idx
    # 4. series_date
    all_bookings.sort(key=lambda b: (-b['priority'], b['moved'], b['series_idx'], b['series_date']))

    gap_by_room = {name: r['gap'] for name, r in rooms.items()}

    # For each room, track granted bookings (as list of (start_dt, end_dt, series_id))
    granted_in_room = {name: [] for name in rooms}

    def to_datetime(d, t):
        return datetime(d.year, d.month, d.day, t.hour, t.minute)

    results = []

    for b in all_bookings:
        room = b['room']
        start_dt = to_datetime(b['date'], b['start'])
        end_dt = start_dt + timedelta(minutes=b['minutes'])
        gap = gap_by_room.get(room, 0)

        # check clash with granted bookings in same room
        clashes = []
        for (g_start, g_end, g_sid) in granted_in_room[room]:
            # clash if overlap or gap not respected
            # no clash if end_dt + gap <= g_start or g_end + gap <= start_dt
            if end_dt + timedelta(minutes=gap) <= g_start:
                continue
            if g_end + timedelta(minutes=gap) <= start_dt:
                continue
            clashes.append((g_start, g_end, g_sid))

        if not clashes:
            granted = True
            blocked_by = None
            granted_in_room[room].append((start_dt, end_dt, b['series_id']))
        else:
            granted = False
            # earliest starting clash
            clashes.sort(key=lambda c: c[0])
            blocked_by = clashes[0][2]

        results.append({
            'date': b['date'].isoformat(),
            'start': b['start'].strftime('%H:%M'),
            'room': room,
            'series': b['series_id'],
            'granted': granted,
            'blocked_by': blocked_by,
            '_sort_date': b['date'],
            '_sort_start': b['start'],
        })

    # Sort output by date, start, room, then original consideration order (stable)
    # We need stable sort preserving consideration order for ties
    # Use index to preserve original order
    for i, r in enumerate(results):
        r['_idx'] = i

    results.sort(key=lambda r: (r['_sort_date'], r['_sort_start'], r['room'], r['_idx']))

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
