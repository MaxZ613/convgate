import json
from datetime import datetime, timedelta
from collections import defaultdict

def solve(data):
    calendars = {cal['id']: cal for cal in data['calendars']}
    exceptions = {(exc['calendar'], exc['day']): exc['runs'] for exc in data['exceptions']}
    holidays = set(data['holidays'])
    trips = {trip['id']: trip for trip in data['trips']}
    updates = {}
    for upd in data['updates']:
        key = (upd['trip'], upd['day'])
        updates[key] = upd['delay']
    
    now_dt = datetime.strptime(data['now'], '%Y-%m-%d %H:%M')
    now_date = now_dt.date()
    now_minutes = now_dt.hour * 60 + now_dt.minute
    within = data['within']
    per_line = data['per_line']
    
    departures = []
    
    for trip_id, trip in trips.items():
        calendar_id = trip['calendar']
        calendar = calendars[calendar_id]
        line = trip['line']
        first_time = trip['first']
        last_time = trip['last']
        every = trip['every']
        
        first_minutes = int(first_time.split(':')[0]) * 60 + int(first_time.split(':')[1])
        last_minutes = int(last_time.split(':')[0]) * 60 + int(last_time.split(':')[1])
        
        from_date = datetime.strptime(calendar['from'], '%Y-%m-%d').date()
        to_date = datetime.strptime(calendar['to'], '%Y-%m-%d').date()
        weekdays = calendar['weekdays']
        
        current_date = min(from_date, now_date - timedelta(days=1))
        while current_date <= max(to_date, now_date + timedelta(days=1)):
            exception_key = (calendar_id, current_date.isoformat())
            
            runs = None
            if exception_key in exceptions:
                runs = exceptions[exception_key]
            else:
                weekday_name = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'][current_date.weekday()]
                if current_date.isoformat() in holidays:
                    runs = 'sun' in weekdays
                else:
                    runs = weekday_name in weekdays
                runs = runs and from_date <= current_date <= to_date
            
            if runs:
                current_time = first_minutes
                while current_time <= last_minutes:
                    planned_minutes = current_time
                    service_day = current_date
                    
                    if planned_minutes >= 24 * 60:
                        actual_day = current_date
                        clock_minutes = planned_minutes - 24 * 60
                    else:
                        actual_day = current_date
                        clock_minutes = planned_minutes
                    
                    update_key = (trip_id, service_day.isoformat())
                    delay = updates.get(update_key)
                    
                    if delay is None:
                        expected_minutes = planned_minutes if delay is None and update_key not in updates else None
                        if update_key not in updates:
                            expected_minutes = planned_minutes
                        else:
                            expected_minutes = None
                    else:
                        expected_minutes = planned_minutes + delay if delay is not None else planned_minutes
                    
                    if update_key in updates:
                        delay = updates[update_key]
                        if delay is None:
                            expected_minutes = None
                        else:
                            expected_minutes = planned_minutes + delay
                    else:
                        expected_minutes = planned_minutes
                    
                    if expected_minutes is not None:
                        if actual_day == now_date:
                            time_diff = expected_minutes - now_minutes
                        else:
                            time_diff = (actual_day - now_date).days * 24 * 60 + expected_minutes - now_minutes
                        
                        is_on_board = time_diff > 0 and time_diff <= within
                    else:
                        time_diff = (actual_day - now_date).days * 24 * 60 + planned_minutes - now_minutes
                        is_on_board = time_diff > 0 and time_diff <= within
                    
                    if is_on_board:
                        departures.append({
                            'line': line,
                            'trip': trip_id,
                            'day': service_day.isoformat(),
                            'planned': f"{(clock_minutes // 60) % 24:02d}:{clock_minutes % 60:02d}",
                            'expected': f"{(expected_minutes // 60) % 24:02d}:{expected_minutes % 60:02d}" if expected_minutes is not None else None,
                            'planned_sort': planned_minutes,
                            'service_day': service_day,
                            'is_cancelled': delay is None and update_key in updates
                        })
                    
                    current_time += every
            
            current_date += timedelta(days=1)
    
    departures.sort(key=lambda x: (x['service_day'].toordinal() * 1440 + x['planned_sort'], x['line'], x['trip'], x['service_day']))
    
    line_counts = defaultdict(int)
    result = []
    
    for dep in departures:
        is_cancelled = dep['is_cancelled']
        
        if not is_cancelled:
            if line_counts[dep['line']] >= per_line:
                continue
            line_counts[dep['line']] += 1
        
        result.append({
            'line': dep['line'],
            'trip': dep['trip'],
            'day': dep['day'],
            'planned': dep['planned'],
            'expected': dep['expected']
        })
    
    return result
