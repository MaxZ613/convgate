import json
from datetime import datetime, timedelta
from collections import defaultdict

def solve(data):
    calendars = {cal['id']: cal for cal in data['calendars']}
    exceptions = {(exc['calendar'], exc['day']): exc['runs'] for exc in data['exceptions']}
    holidays = set(data['holidays'])
    trips = {trip['id']: trip for trip in data['trips']}
    updates = {(upd['trip'], upd['day']): upd['delay'] for upd in data['updates']}
    
    now_dt = datetime.strptime(data['now'], '%Y-%m-%d %H:%M')
    now_date = now_dt.date()
    now_minutes = now_dt.hour * 60 + now_dt.minute
    within = data['within']
    per_line = data['per_line']
    
    departures = []
    
    # For each trip, generate departures
    for trip_id, trip in trips.items():
        line = trip['line']
        cal_id = trip['calendar']
        calendar = calendars[cal_id]
        first_time = trip['first']
        last_time = trip['last']
        every = trip['every']
        
        # Parse times (can go past 24 hours)
        first_h, first_m = map(int, first_time.split(':'))
        first_mins = first_h * 60 + first_m
        last_h, last_m = map(int, last_time.split(':'))
        last_mins = last_h * 60 + last_m
        
        # Generate service days to check (a few days around now)
        check_days = []
        for offset in range(-2, 5):
            check_day = now_date + timedelta(days=offset)
            check_days.append(check_day)
        
        for service_day in check_days:
            # Check if calendar runs on this service day
            if not calendar_runs(service_day, calendar, exceptions, holidays):
                continue
            
            # Generate departures for this trip on this service day
            current_mins = first_mins
            while current_mins <= last_mins:
                # Convert service day time to actual datetime
                service_day_time = datetime.combine(service_day, datetime.min.time()) + timedelta(minutes=current_mins)
                actual_date = service_day_time.date()
                actual_time = service_day_time.time()
                actual_minutes = service_day_time.hour * 60 + service_day_time.minute
                
                # Check if this departure is relevant
                minutes_from_now = None
                if actual_date == now_date:
                    minutes_from_now = actual_minutes - now_minutes
                elif actual_date > now_date:
                    minutes_from_now = (actual_date - now_date).days * 24 * 60 + actual_minutes - now_minutes
                
                if minutes_from_now is not None and 0 < minutes_from_now <= within:
                    # Get update if exists
                    delay = updates.get((trip_id, str(service_day)))
                    
                    planned_time = f"{actual_time.hour:02d}:{actual_time.minute:02d}"
                    
                    if (trip_id, str(service_day)) not in updates:
                        # No update, use planned time
                        expected_time = planned_time
                        expected_mins = actual_minutes
                    else:
                        # Has update
                        if isinstance(delay, int):
                            expected_mins = actual_minutes + delay
                            if delay <= 0:
                                # Early or on time, show planned time
                                expected_time = planned_time
                            else:
                                # Late, calculate expected time
                                expected_dt = datetime.combine(service_day, datetime.min.time()) + timedelta(minutes=expected_mins)
                                expected_time = f"{expected_dt.hour:02d}:{expected_dt.minute:02d}"
                        else:
                            # Cancelled
                            expected_time = None
                            expected_mins = actual_minutes
                    
                    departures.append({
                        'line': line,
                        'trip': trip_id,
                        'day': str(service_day),
                        'planned': planned_time,
                        'expected': expected_time,
                        'planned_mins': actual_minutes + (actual_date - now_date).days * 1440,
                        'expected_mins': expected_mins,
                        'service_day': service_day,
                        'is_cancelled': delay is None and (trip_id, str(service_day)) in updates
                    })
                
                current_mins += every
    
    # Sort departures
    departures.sort(key=lambda x: (
        x['planned_mins'],
        x['line'],
        x['trip'],
        x['service_day']
    ))
    
    # Filter by per_line
    line_counts = defaultdict(int)
    result = []
    for dep in departures:
        if dep['is_cancelled']:
            result.append(dep)
        else:
            if line_counts[dep['line']] < per_line:
                result.append(dep)
                line_counts[dep['line']] += 1
    
    # Re-sort result by planned time
    result.sort(key=lambda x: (
        x['planned_mins'],
        x['line'],
        x['trip'],
        x['service_day']
    ))
    
    output = []
    for dep in result:
        output.append({
            'line': dep['line'],
            'trip': dep['trip'],
            'day': dep['day'],
            'planned': dep['planned'],
            'expected': dep['expected']
        })
    
    return output

def calendar_runs(day, calendar, exceptions, holidays):
    day_str = str(day)
    
    # Check exception first
    if (calendar['id'], day_str) in exceptions:
        return exceptions[(calendar['id'], day_str)]
    
    # Check if within period
    from_date = datetime.strptime(calendar['from'], '%Y-%m-%d').date()
    to_date = datetime.strptime(calendar['to'], '%Y-%m-%d').date()
    if not (from_date <= day <= to_date):
        return False
    
    # Check if holiday (holidays are treated as Sunday)
    if day_str in holidays:
        return 'sun' in calendar['weekdays']
    
    # Check weekday
    weekday_names = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']
    weekday_index = day.weekday()
    if weekday_index == 6:
        weekday_index = 6
    else:
        weekday_index = (weekday_index + 1) % 7
    
    return weekday_names[day.weekday()] in calendar['weekdays']
