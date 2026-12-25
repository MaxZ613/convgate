import json
from datetime import datetime, timedelta
from collections import defaultdict

def solve(data):
    calendars = {c['id']: c for c in data['calendars']}
    exceptions = {(e['calendar'], e['day']): e['runs'] for e in data['exceptions']}
    holidays = set(data['holidays'])
    trips = {t['id']: t for t in data['trips']}
    updates = {(u['trip'], u['day']): u['delay'] for u in data['updates']}
    
    now = datetime.strptime(data['now'], '%Y-%m-%d %H:%M')
    now_date = now.date()
    now_time_minutes = now.hour * 60 + now.minute
    within = data['within']
    per_line = data['per_line']
    
    departures = []
    
    for trip_id, trip in trips.items():
        calendar_id = trip['calendar']
        calendar = calendars[calendar_id]
        line = trip['line']
        first_time = trip['first']
        last_time = trip['last']
        every_minutes = trip['every']
        
        first_minutes = int(first_time.split(':')[0]) * 60 + int(first_time.split(':')[1])
        last_minutes = int(last_time.split(':')[0]) * 60 + int(last_time.split(':')[1])
        
        from_date = datetime.strptime(calendar['from'], '%Y-%m-%d').date()
        to_date = datetime.strptime(calendar['to'], '%Y-%m-%d').date()
        weekdays = calendar['weekdays']
        weekday_map = {'mon': 0, 'tue': 1, 'wed': 2, 'thu': 3, 'fri': 4, 'sat': 5, 'sun': 6}
        weekday_set = {weekday_map[d] for d in weekdays}
        
        current_date = min(from_date, now_date - timedelta(days=1))
        while current_date <= max(to_date, now_date + timedelta(days=1)):
            runs = None
            if (calendar_id, str(current_date)) in exceptions:
                runs = exceptions[(calendar_id, str(current_date))]
            else:
                if str(current_date) in holidays:
                    runs = 6 in weekday_set
                else:
                    runs = current_date.weekday() in weekday_set
                runs = runs and from_date <= current_date <= to_date
            
            if runs:
                current_minutes = first_minutes
                while current_minutes <= last_minutes:
                    planned_minutes = current_minutes
                    service_day = current_date
                    
                    if planned_minutes >= 24 * 60:
                        service_day = current_date
                        clock_minutes = planned_minutes % (24 * 60)
                    else:
                        clock_minutes = planned_minutes
                    
                    update_key = (trip_id, str(service_day))
                    if update_key in updates:
                        delay = updates[update_key]
                        if delay is None:
                            expected_minutes = None
                        else:
                            expected_minutes = planned_minutes + delay
                    else:
                        if planned_minutes >= 24 * 60 or (planned_minutes > 0 and planned_minutes % 60 == planned_minutes % 60):
                            expected_minutes = planned_minutes
                        else:
                            expected_minutes = planned_minutes
                    
                    if expected_minutes is None:
                        is_cancelled = True
                        check_time = planned_minutes
                    else:
                        is_cancelled = False
                        check_time = expected_minutes
                    
                    check_time += (service_day - now_date).days * 24 * 60
                    if check_time > now_time_minutes and check_time <= now_time_minutes + within:
                        departures.append({
                            'line': line,
                            'trip': trip_id,
                            'day': str(service_day),
                            'planned_minutes': planned_minutes,
                            'planned_clock': clock_minutes,
                            'expected_minutes': expected_minutes,
                            'is_cancelled': is_cancelled,
                            'service_day': service_day
                        })
                    
                    current_minutes += every_minutes
            
            current_date += timedelta(days=1)
    
    departures.sort(key=lambda x: (x['service_day'].toordinal() * 1440 + x['planned_minutes'], x['line'], x['trip'], x['service_day']))
    
    line_counts = defaultdict(int)
    result = []
    
    for dep in departures:
        if not dep['is_cancelled']:
            if line_counts[dep['line']] >= per_line:
                continue
            line_counts[dep['line']] += 1
        
        planned_minutes = dep['planned_clock']
        planned_hours = planned_minutes // 60
        planned_mins = planned_minutes % 60
        planned_str = f"{planned_hours:02d}:{planned_mins:02d}"
        
        if dep['expected_minutes'] is None:
            expected_str = None
        else:
            exp_minutes = dep['expected_minutes']
            if exp_minutes >= 24 * 60:
                exp_minutes = exp_minutes % (24 * 60)
            exp_hours = exp_minutes // 60
            exp_mins = exp_minutes % 60
            expected_str = f"{exp_hours:02d}:{exp_mins:02d}"
        
        result.append({
            'line': dep['line'],
            'trip': dep['trip'],
            'day': dep['day'],
            'planned': planned_str,
            'expected': expected_str
        })
    
    return result
