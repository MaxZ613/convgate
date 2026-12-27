def solve(data):
    from datetime import date, timedelta
    calendars = {c['id']: c for c in data['calendars']}
    exceptions = {(e['calendar'], e['day']): e['runs'] for e in data['exceptions']}
    holidays = set(data['holidays'])
    updates = {(u['trip'], u['day']): u['delay'] for u in data['updates']}
    now_str = data['now']
    now_date = date.fromisoformat(now_str[:10])
    now_minutes = int(now_str[11:13]) * 60 + int(now_str[14:16])
    epoch = date(2000, 1, 1)
    now_abs = (now_date - epoch).days * 1440 + now_minutes
    within = data['within']
    per_line = data['per_line']

    def time_to_min(t):
        return int(t[:2]) * 60 + int(t[3:5])

    def calendar_runs(cal_id, day_str, d):
        if (cal_id, day_str) in exceptions:
            return exceptions[(cal_id, day_str)]
        cal = calendars[cal_id]
        if not (date.fromisoformat(cal['from']) <= d <= date.fromisoformat(cal['to'])):
            return False
        if day_str in holidays:
            weekday = 'sun'
        else:
            weekday = ['mon','tue','wed','thu','fri','sat','sun'][d.weekday()]
        return weekday in cal['weekdays']

    board = []
    start_day = now_date - timedelta(days=2)
    end_day = now_date + timedelta(days=2)
    d = start_day
    while d <= end_day:
        day_str = d.isoformat()
        day_abs_base = (d - epoch).days * 1440
        for trip in data['trips']:
            if not calendar_runs(trip['calendar'], day_str, d):
                continue
            first = time_to_min(trip['first'])
            last = time_to_min(trip['last'])
            every = trip['every']
            raw_delay = updates.get((trip['id'], day_str), 0)
            cancelled = (raw_delay is None)
            delay_val = 0 if (cancelled or raw_delay <= 0) else raw_delay
            t = first
            while t <= last:
                planned_abs = day_abs_base + t
                expected_abs = planned_abs if cancelled else planned_abs + delay_val
                if expected_abs > now_abs and expected_abs <= now_abs + within:
                    planned_hhmm = f"{(t // 60) % 24:02d}:{t % 60:02d}"
                    if cancelled:
                        expected_hhmm = None
                    else:
                        et = t + delay_val
                        expected_hhmm = f"{(et // 60) % 24:02d}:{et % 60:02d}"
                    board.append({
                        'line': trip['line'], 'trip': trip['id'], 'day': day_str,
                        'planned': planned_hhmm, 'expected': expected_hhmm,
                        '_planned_abs': planned_abs, '_cancelled': cancelled
                    })
                t += every
        d += timedelta(days=1)

    board.sort(key=lambda x: (x['_planned_abs'], x['line'], x['trip'], x['day']))
    line_counts = {}
    result = []
    for dep in board:
        line = dep['line']
        if not dep['_cancelled']:
            count = line_counts.get(line, 0)
            if count >= per_line:
                continue
            line_counts[line] = count + 1
        result.append({'line': dep['line'], 'trip': dep['trip'], 'day': dep['day'],
                       'planned': dep['planned'], 'expected': dep['expected']})
    return result
