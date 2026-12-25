from datetime import datetime, timedelta
import json

def solve(data):
    calendars = {cal['id']: cal for cal in data['calendars']}
    exceptions = {(exc['calendar'], exc['day']): exc['runs'] for exc in data['exceptions']}
    holidays = set(data['holidays'])
    trips = {trip['id']: trip for trip in data['trips']}
    updates = {(upd['trip'], upd['day']): upd['delay'] and max(0, upd['delay']) for upd in data['updates']}
    
    now = datetime.strptime(data['now'], '%Y-%m-%d %H:%M')
    within = data['within']
    per_line = data['per_line']
    
    weekday_names = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']
    
    def date_to_weekday(date_str):
        d = datetime.strptime(date_str, '%Y-%m-%d')
        return weekday_names[d.weekday()]
    
    def calendar_runs_on_day(cal_id, day_str):
        if (cal_id, day_str) in exceptions:
            return exceptions[(cal_id, day_str)]
        
        cal = calendars[cal_id]
        day_date = datetime.strptime(day_str, '%Y-%m-%d')
        from_date = datetime.strptime(cal['from'], '%Y-%m-%d')
        to_date = datetime.strptime(cal['to'], '%Y-%m-%d')
        
        if not (from_date <= day_date <= to_date):
            return False
        
        if day_str in holidays:
            return 'sun' in cal['weekdays']
        
        weekday = date_to_weekday(day_str)
        return weekday in cal['weekdays']
    
    def time_to_minutes(time_str):
        h, m = map(int, time_str.split(':'))
        return h * 60 + m
    
    def minutes_to_time(minutes):
        h = (minutes // 60) % 24
        m = minutes % 60
        return f"{h:02d}:{m:02d}"
    
    departures = []
    
    for trip_id, trip in trips.items():
        cal_id = trip['calendar']
        line = trip['line']
        first_min = time_to_minutes(trip['first'])
        last_min = time_to_minutes(trip['last'])
        every_min = trip['every']
        
        # Find service days to consider (now's day and the day before)
        now_day = now.date()
        yesterday = now_day - timedelta(days=1)
        tomorrow = now_day + timedelta(days=1)
        
        for service_day in [yesterday, now_day, tomorrow]:
            day_str = service_day.strftime('%Y-%m-%d')
            
            if not calendar_runs_on_day(cal_id, day_str):
                continue
            
            current_min = first_min
            while current_min <= last_min:
                planned_min = current_min
                planned_time_str = minutes_to_time(planned_min)
                
                # Convert service time to clock time
                if planned_min < 24 * 60:
                    planned_datetime = datetime.combine(service_day, datetime.strptime(planned_time_str, '%H:%M').time())
                else:
                    next_day = service_day + timedelta(days=1)
                    clock_min = planned_min - 24 * 60
                    clock_time_str = minutes_to_time(clock_min)
                    planned_datetime = datetime.combine(next_day, datetime.strptime(clock_time_str, '%H:%M').time())
                
                delay = updates.get((trip_id, day_str), None)
                is_cancelled = delay is None and (trip_id, day_str) in updates
                
                if is_cancelled:
                    expected_datetime = None
                else:
                    if delay is None:
                        delay = 0
                    expected_datetime = planned_datetime + timedelta(minutes=delay)
                    if expected_datetime < planned_datetime and delay < 0:
                        pass
                
                departures.append({
                    'line': line,
                    'trip': trip_id,
                    'day': day_str,
                    'service_day': service_day,
                    'planned_datetime': planned_datetime,
                    'expected_datetime': expected_datetime,
                    'planned_min': planned_min,
                    'is_cancelled': is_cancelled
                })
                
                current_min += every_min
    
    # Filter departures
    board_departures = []
    for dep in departures:
        if dep['is_cancelled']:
            if dep['planned_datetime'] > now and dep['planned_datetime'] <= now + timedelta(minutes=within):
                board_departures.append(dep)
        else:
            if dep['expected_datetime'] > now and dep['expected_datetime'] <= now + timedelta(minutes=within):
                board_departures.append(dep)
    
    # Sort departures
    board_departures.sort(key=lambda d: (d['planned_min'], d['line'], d['trip'], d['service_day']))
    
    # Apply per_line limit
    final_departures = []
    line_counts = {}
    
    for dep in board_departures:
        if dep['is_cancelled']:
            final_departures.append(dep)
        else:
            line = dep['line']
            if line_counts.get(line, 0) < per_line:
                final_departures.append(dep)
                line_counts[line] = line_counts.get(line, 0) + 1
    
    # Sort again for output
    final_departures.sort(key=lambda d: (d['planned_min'], d['line'], d['trip'], d['service_day']))
    
    result = []
    for dep in final_departures:
        planned_time_str = minutes_to_time(dep['planned_min'])
        if dep['is_cancelled']:
            expected_time_str = None
        else:
            expected_min = int((dep['expected_datetime'] - datetime.combine(dep['service_day'], datetime.min.time())).total_seconds() / 60)
            if expected_min >= 24 * 60:
                expected_min -= 24 * 60
            expected_time_str = minutes_to_time(expected_min)
        
        result.append({
            'line': dep['line'],
            'trip': dep['trip'],
            'day': dep['day'],
            'planned': planned_time_str,
            'expected': expected_time_str
        })
    
    return result
