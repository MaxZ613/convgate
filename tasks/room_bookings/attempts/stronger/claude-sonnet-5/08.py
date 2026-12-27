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
    h = mins // 60
    m = mins % 60
    return f"{h:02d}:{m:02d}"


def gen_series_dates(s):
    first = parse_date(s['first'])
    stop = parse_date(s['stop']) if s.get('stop') else None
    times = s.get('times')
    repeat = s['repeat']
    every = s['every']
    dates = []

    if repeat == 'weekly':
        weekdays = set(s['weekdays'])
        # find monday of the week containing 'first'
        first_monday = first - timedelta(days=first.weekday())
        week_num = 0
        count = 0
        # we need to iterate weeks until we exceed stop or times
        max_weeks = 1100 // 7 + 5  # safety bound based on max 1000 days apart plus margin
        # but better: iterate until date exceeds some bound
        # bound: stop date, or if no stop, we need a hard limit based on times and period
        # We'll iterate week by week, every 'every' weeks starting at first_monday
        w = 0
        while True:
            week_start = first_monday + timedelta(weeks=w * every)
            # safety: if week_start way beyond any reasonable range, stop
            if stop and week_start > stop + timedelta(days=400):
                break
            if not stop and times is not None and count >= times:
                break
            # generate days in this week for weekdays, sorted
            days_in_week = []
            for wd in sorted(weekdays):
                day = week_start + timedelta(days=wd - 1)
                days_in_week.append(day)
            days_in_week.sort()
            for day in days_in_week:
                if day < first:
                    continue
                if stop and day >= stop:
                    continue
                if times is not None and count >= times:
                    break
                dates.append(day)
                count += 1
            if times is not None and count >= times:
                break
            w += 1
            # safety break for infinite loop when no stop and no times (shouldn't happen per spec, but guard)
            if w > 20000:
                break
        dates.sort()
    else:  # monthly
        day_of_month = first.day
        month_first = first.month
        year_first = first.year
        count = 0
        i = 0
        while True:
            total_months = (year_first * 12 + (month_first - 1)) + i * every
            y = total_months // 12
            m = total_months % 12 + 1
            # safety bound
            if stop:
                # if year way beyond stop, break
                if date(y, m, 1) > stop + timedelta(days=400):
                    break
            if not stop and times is not None and count >= times:
                break
            # check if day_of_month valid in this month
            import calendar
            last_day = calendar.monthrange(y, m)[1]
            if day_of_month <= last_day:
                day = date(y, m, day_of_month)
                if day >= first:
                    if not (stop and day >= stop):
                        if times is None or count < times:
                            dates.append(day)
                            count += 1
                        else:
                            break
            if times is not None and count >= times:
                break
            i += 1
            if i > 20000:
                break
    return dates


def solve(data):
    period_from = parse_date(data['from'])
    period_to = parse_date(data['to'])
    closed = set(parse_date(d) for d in data['closed'])
    rooms = {r['name']: r['gap'] for r in data['rooms']}
    series_list = data['series']

    all_bookings = []  # each: dict with info

    for idx, s in enumerate(series_list):
        sid = s['id']
        room = s['room']
        priority = s['priority']
        start_time = parse_time(s['start'])
        minutes = s['minutes']
        skip = set(parse_date(d) for d in s.get('skip', []))
        moves = {parse_date(m['date']): m for m in s.get('moves', [])}

        series_dates = gen_series_dates(s)

        for sdate in series_dates:
            if sdate in skip:
                continue
            moved = False
            if sdate in moves:
                mv = moves[sdate]
                to_date = parse_date(mv['to_date'])
                to_start = parse_time(mv['to_start'])
                booking_date = to_date
                booking_start = to_start
                moved = True
            else:
                booking_date = sdate
                booking_start = start_time

            # filter: dropped if day closed or outside period
            if booking_date in closed:
                continue
            if booking_date < period_from or booking_date > period_to:
                continue

            all_bookings.append({
                'sid': sid,
                'room': room,
                'priority': priority,
                'moved': moved,
                'series_idx': idx,
                'series_date': sdate,
                'date': booking_date,
                'start': booking_start,
                'minutes': minutes,
            })

    # sort for consideration order
    def consideration_key(b):
        return (-b['priority'], 1 if b['moved'] else 0, b['series_idx'], b['series_date'])

    ordered = sorted(all_bookings, key=consideration_key)

    # process clashes per room
    granted_bookings = {room_name: [] for room_name in rooms}  # list of granted booking dicts for that room

    results = []

    for b in ordered:
        room = b['room']
        gap = rooms[room]
        b_start = b['start']
        b_end = b['start'] + b['minutes']
        b_date = b['date']

        # convert to absolute minutes using date ordinal for comparison across days
        b_start_abs = b_date.toordinal() * 1440 + b_start
        b_end_abs = b_date.toordinal() * 1440 + b_end

        clashing = []
        for gb in granted_bookings[room]:
            g_start_abs = gb['date'].toordinal() * 1440 + gb['start']
            g_end_abs = gb['date'].toordinal() * 1440 + gb['start'] + gb['minutes']
            # clash if overlap or gap violation
            # no clash if b_end_abs + gap <= g_start_abs or g_end_abs + gap <= b_start_abs
            if not (b_end_abs + gap <= g_start_abs or g_end_abs + gap <= b_start_abs):
                clashing.append(gb)

        if not clashing:
            granted = True
            blocked_by = None
            granted_bookings[room].append(b)
        else:
            granted = False
            # the one that starts earliest
            earliest = min(clashing, key=lambda x: (x['date'].toordinal() * 1440 + x['start']))
            blocked_by = earliest['sid']

        results.append({
            'date': fmt_date(b['date']),
            'start': fmt_time(b['start']),
            'room': b['room'],
            'series': b['sid'],
            'granted': granted,
            'blocked_by': blocked_by,
            '_sort_date': b['date'],
            '_sort_start': b['start'],
            '_sort_room': b['room'],
        })

    # final output order: by date, start, room; ties by consideration order (stable sort preserves this
    # since results currently in consideration order)
    final_order = sorted(range(len(results)), key=lambda i: (
        results[i]['_sort_date'], results[i]['_sort_start'], results[i]['_sort_room'], i
    ))

    output = []
    for i in final_order:
        r = results[i]
        output.append({
            'date': r['date'],
            'start': r['start'],
            'room': r['room'],
            'series': r['series'],
            'granted': r['granted'],
            'blocked_by': r['blocked_by'],
        })

    return output
