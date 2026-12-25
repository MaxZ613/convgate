from datetime import datetime, timedelta
import json

def solve(data):
    calendars = {c['id']: c for c in data['calendars']}
    exceptions = {(e['calendar'], e['day']): e['runs'] for e in data['exceptions']}
    holidays = set(data['holidays'])
    trips = {t['id']: t for t in data['trips']}
    updates = {(u['trip'], u['day']): u['delay'] for u in data['updates']}
    
    now_str = data['now']
    within = data['within']
    per_line = data['per_line']
    
    now_dt = datetime.strptime(now_str, "%Y-%m-%d %H:%M")
    now_date = now_dt.date()
    now_time_minutes = now_dt.hour * 60 + now_dt.minute
    
    def weekday_name(date):
        days = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']
        return days[date.weekday()]
    
    def calendar_runs(calendar_id, service_day):
        cal = calendars[calendar_id]
        day_str = service_day.isoformat()
        
        if (calendar_id, day_str) in exceptions:
            return exceptions[(calendar_id, day_str)]
        
        if service_day < datetime.strptime(cal['from'], "%Y-%m-%d").date():
            return False
        if service_day > datetime.strptime(cal['to'], "%Y-%m-%d").date():
            return False
        
        if day_str in holidays:
            return 'sun' in cal['weekdays']
        
        return weekday_name(service_day) in cal['weekdays']
    
    def time_to_minutes(time_str):
        h, m = map(int, time_str.split(':'))
        return h * 60 + m
    
    def minutes_to_time(minutes):
        h = (minutes // 60) % 24
        m = minutes % 60
        return f"{h:02d}:{m:02d}"
    
    departures = []
    
    for trip_id, trip in trips.items():
        calendar_id = trip['calendar']
        line = trip['line']
        first_minutes = time_to_minutes(trip['first'])
        last_minutes = time_to_minutes(trip['last'])
        every = trip['every']
        
        service_day = now_date
        for offset in range(-1, 2):
            check_day = now_date + timedelta(days=offset)
            
            if not calendar_runs(calendar_id, check_day):
                continue
            
            planned_time = first_minutes
            while planned_time <= last_minutes:
                day_str = check_day.isoformat()
                update_key = (trip_id, day_str)
                
                delay = updates.get(update_key, 0)
                
                if delay is None:
                    expected_minutes = None
                else:
                    expected_minutes = planned_time + delay
                
                if expected_minutes is None:
                    board_time = planned_time
                elif expected_minutes >= 24 * 60:
                    board_time = expected_minutes
                else:
                    board_time = expected_minutes
                
                is_on_board = False
                if expected_minutes is not None:
                    if check_day == now_date:
                        is_on_board = board_time > now_time_minutes and board_time <= now_time_minutes + within
                    elif check_day == now_date + timedelta(days=1):
                        adjusted_expected = expected_minutes + 24 * 60
                        is_on_board = adjusted_expected <= now_time_minutes + within
                    elif check_day == now_date - timedelta(days=1):
                        adjusted_expected = expected_minutes - 24 * 60
                        is_on_board = adjusted_expected > now_time_minutes and adjusted_expected <= now_time_minutes + within
                else:
                    if check_day == now_date:
                        is_on_board = planned_time > now_time_minutes and planned_time <= now_time_minutes + within
                    elif check_day == now_date + timedelta(days=1):
                        is_on_board = planned_time + 24 * 60 <= now_time_minutes + within
                    elif check_day == now_date - timedelta(days=1):
                        is_on_board = planned_time - 24 * 60 > now_time_minutes and planned_time - 24 * 60 <= now_time_minutes + within
                
                if is_on_board:
                    departures.append({
                        'line': line,
                        'trip': trip_id,
                        'day': day_str,
                        'planned': minutes_to_time(planned_time),
                        'expected': minutes_to_time(expected_minutes) if expected_minutes is not None else None,
                        'planned_minutes': planned_time,
                        'service_day': check_day
                    })
                
                planned_time += every
    
    departures.sort(key=lambda x: (x['service_day'].toordinal() * 1440 + x['planned_minutes'], x['line'], x['trip'], x['service_day']))
    
    line_counts = {}
    board = []
    
    for dep in departures:
        line = dep['line']
        if dep['expected'] is None:
            board.append(dep)
        else:
            if line not in line_counts:
                line_counts[line] = 0
            
            if line_counts[line] < per_line:
                board.append(dep)
                line_counts[line] += 1
    
    result = []
    for dep in board:
        result.append({
            'line': dep['line'],
            'trip': dep['trip'],
            'day': dep['day'],
            'planned': dep['planned'],
            'expected': dep['expected']
        })
    
    return result
