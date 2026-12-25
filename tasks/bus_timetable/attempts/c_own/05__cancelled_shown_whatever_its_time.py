import json
from datetime import datetime, timedelta
from collections import defaultdict

def solve(data):
    calendars = {cal['id']: cal for cal in data['calendars']}
    exceptions = {(exc['calendar'], exc['day']): exc['runs'] for exc in data['exceptions']}
    holidays = set(data['holidays'])
    trips = {trip['id']: trip for trip in data['trips']}
    updates = {(upd['trip'], upd['day']): upd['delay'] for upd in data['updates']}
    
    now = datetime.strptime(data['now'], '%Y-%m-%d %H:%M')
    within = data['within']
    per_line = data['per_line']
    
    weekday_names = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']
    
    def day_of_week(date_str):
        d = datetime.strptime(date_str, '%Y-%m-%d')
        return weekday_names[d.weekday()]
    
    def calendar_runs_on(cal_id, date_str):
        if (cal_id, date_str) in exceptions:
            return exceptions[(cal_id, date_str)]
        
        cal = calendars[cal_id]
        d = datetime.strptime(date_str, '%Y-%m-%d')
        from_d = datetime.strptime(cal['from'], '%Y-%m-%d')
        to_d = datetime.strptime(cal['to'], '%Y-%m-%d')
        
        if not (from_d <= d <= to_d):
            return False
        
        if date_str in holidays:
            return 'sun' in cal['weekdays']
        
        return day_of_week(date_str) in cal['weekdays']
    
    def time_to_minutes(time_str):
        h, m = map(int, time_str.split(':'))
        return h * 60 + m
    
    def minutes_to_time(minutes):
        h = (minutes // 60) % 24
        m = minutes % 60
        return f"{h:02d}:{m:02d}"
    
    def get_departures():
        departures = []
        
        now_date = now.date()
        now_minutes = now.hour * 60 + now.minute
        
        for trip_id, trip in trips.items():
            cal_id = trip['calendar']
            line = trip['line']
            first = time_to_minutes(trip['first'])
            last = time_to_minutes(trip['last'])
            every = trip['every']
            
            for days_offset in range(-2, 3):
                service_day = now_date + timedelta(days=days_offset)
                service_day_str = service_day.strftime('%Y-%m-%d')
                
                if not calendar_runs_on(cal_id, service_day_str):
                    continue
                
                current = first
                while current <= last:
                    planned_minutes = current
                    
                    if service_day == now_date:
                        expected_minutes = planned_minutes
                    else:
                        expected_minutes = planned_minutes + (service_day - now_date).days * 24 * 60
                    
                    delay = updates.get((trip_id, service_day_str))
                    is_cancelled = delay is None and (trip_id, service_day_str) in updates
                    
                    if is_cancelled:
                        expected = None
                    else:
                        actual_delay = delay if delay is not None else 0
                        if actual_delay > 0:
                            expected_minutes += actual_delay
                        expected = expected_minutes
                    
                    if expected is None or expected > now_minutes:
                        if expected is None or expected <= now_minutes + within:
                            departures.append({
                                'line': line,
                                'trip': trip_id,
                                'day': service_day_str,
                                'planned': planned_minutes,
                                'expected': expected,
                                'is_cancelled': is_cancelled
                            })
                    
                    current += every
        
        return departures
    
    departures = get_departures()
    
    departures.sort(key=lambda x: (
        datetime.strptime(x['day'], '%Y-%m-%d') + timedelta(minutes=x['planned']),
        x['line'],
        x['trip'],
        datetime.strptime(x['day'], '%Y-%m-%d')
    ))
    
    line_counts = defaultdict(int)
    result = []
    
    for dep in departures:
        if not dep['is_cancelled']:
            if line_counts[dep['line']] >= per_line:
                continue
            line_counts[dep['line']] += 1
        
        result.append({
            'line': dep['line'],
            'trip': dep['trip'],
            'day': dep['day'],
            'planned': minutes_to_time(dep['planned']),
            'expected': minutes_to_time(dep['expected']) if dep['expected'] is not None else None
        })
    
    return result
