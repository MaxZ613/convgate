import json
from datetime import datetime, timedelta
from collections import defaultdict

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
    
    weekday_map = {'mon': 0, 'tue': 1, 'wed': 2, 'thu': 3, 'fri': 4, 'sat': 5, 'sun': 6}
    
    def calendar_runs_on_day(cal_id, day):
        cal = calendars[cal_id]
        from_date = datetime.strptime(cal['from'], "%Y-%m-%d").date()
        to_date = datetime.strptime(cal['to'], "%Y-%m-%d").date()
        
        # Check exception first
        if (cal_id, str(day)) in exceptions:
            return exceptions[(cal_id, str(day))]
        
        # Check if in period
        if not (from_date <= day <= to_date):
            return False
        
        # Check if holiday (counts as Sunday)
        if str(day) in holidays:
            return 6 in [weekday_map[w] for w in cal['weekdays']]
        
        # Check weekday
        return day.weekday() in [weekday_map[w] for w in cal['weekdays']]
    
    def time_to_minutes(time_str):
        h, m = map(int, time_str.split(':'))
        return h * 60 + m
    
    def minutes_to_time(minutes):
        m = minutes % 1440
        h = m // 60
        m = m % 60
        return f"{h:02d}:{m:02d}"
    
    departures = []
    
    # Generate all departures
    for trip_id, trip in trips.items():
        cal_id = trip['calendar']
        line = trip['line']
        first_minutes = time_to_minutes(trip['first'])
        last_minutes = time_to_minutes(trip['last'])
        every = trip['every']
        
        # Check if calendar runs today and tomorrow (for 24+ hour times)
        for day_offset in range(-1, 2):
            service_day = now_date + timedelta(days=day_offset)
            if not calendar_runs_on_day(cal_id, service_day):
                continue
            
            # Generate departures for this service day
            current = first_minutes
            while current <= last_minutes:
                planned_minutes = current
                service_day_str = str(service_day)
                
                # Check update
                delay = updates.get((trip_id, service_day_str), 0)
                
                # Calculate expected time
                if delay is None:  # Cancelled
                    expected_minutes = None
                else:
                    expected_minutes = planned_minutes + delay
                
                # Convert to actual datetime for comparison with now
                # Service day time to calendar time
                actual_date = service_day
                actual_minutes = planned_minutes
                
                if planned_minutes >= 1440:
                    actual_date = service_day + timedelta(days=1)
                    actual_minutes = planned_minutes - 1440
                
                actual_dt = datetime.combine(actual_date, datetime.min.time()) + timedelta(minutes=actual_minutes)
                
                # Check if departure is on the board
                minutes_after_now = (actual_dt + timedelta(minutes=delay or 0) - now_dt).total_seconds() / 60
                
                if minutes_after_now > 0 and minutes_after_now <= within:
                    departures.append({
                        'line': line,
                        'trip': trip_id,
                        'day': service_day_str,
                        'planned': minutes_to_time(planned_minutes),
                        'expected': minutes_to_time(expected_minutes) if expected_minutes is not None else None,
                        'planned_minutes': planned_minutes,
                        'expected_minutes': expected_minutes,
                        'actual_expected_dt': actual_dt + timedelta(minutes=delay if delay else 0) if expected_minutes is not None else None,
                        'is_cancelled': delay is None,
                        'service_day': service_day
                    })
                
                current += every
    
    # Sort departures by planned time, then line, then trip id, then service day
    departures.sort(key=lambda x: (x['service_day'].toordinal() * 1440 + x['planned_minutes'], x['line'], x['trip'], x['service_day']))
    
    # Apply per_line limit (keep cancelled, don't count them)
    line_counts = defaultdict(int)
    result = []
    
    for dep in departures:
        line = dep['line']
        if dep['is_cancelled']:
            result.append(dep)
        else:
            if line_counts[line] < per_line:
                result.append(dep)
                line_counts[line] += 1
            else:
                continue
    
    # Format output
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
