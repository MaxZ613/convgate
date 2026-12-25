from datetime import datetime, timedelta
import json

def solve(data):
    calendars = {cal['id']: cal for cal in data['calendars']}
    exceptions = {(exc['calendar'], exc['day']): exc['runs'] for exc in data['exceptions']}
    holidays = set(data['holidays'])
    trips = {trip['id']: trip for trip in data['trips']}
    updates = {(upd['trip'], upd['day']): upd['delay'] and max(0, upd['delay']) for upd in data['updates']}
    
    now = datetime.strptime(data['now'], "%Y-%m-%d %H:%M")
    within = data['within']
    per_line = data['per_line']
    
    weekday_map = {'mon': 0, 'tue': 1, 'wed': 2, 'thu': 3, 'fri': 4, 'sat': 5, 'sun': 6}
    
    def calendar_runs_on(cal_id, day_str):
        """Check if calendar runs on given day"""
        cal = calendars[cal_id]
        day = datetime.strptime(day_str, "%Y-%m-%d").date()
        
        # Check exception first
        if (cal_id, day_str) in exceptions:
            return exceptions[(cal_id, day_str)]
        
        # Check if in period
        from_date = datetime.strptime(cal['from'], "%Y-%m-%d").date()
        to_date = datetime.strptime(cal['to'], "%Y-%m-%d").date()
        if not (from_date <= day <= to_date):
            return False
        
        # Check if holiday (counts as Sunday)
        if day_str in holidays:
            return 6 in [weekday_map[wd] for wd in cal['weekdays']]
        
        # Check weekday
        return day.weekday() in [weekday_map[wd] for wd in cal['weekdays']]
    
    def time_to_minutes(time_str):
        """Convert HH:MM to minutes"""
        h, m = map(int, time_str.split(':'))
        return h * 60 + m
    
    def minutes_to_time(minutes):
        """Convert minutes to HH:MM (0-1439)"""
        h = (minutes // 60) % 24
        m = minutes % 60
        return f"{h:02d}:{m:02d}"
    
    def datetime_to_minutes(dt):
        """Convert datetime to minutes since start of day"""
        return dt.hour * 60 + dt.minute
    
    # Collect all departures
    departures = []
    
    for trip_id, trip in trips.items():
        cal_id = trip['calendar']
        line = trip['line']
        first_min = time_to_minutes(trip['first'])
        last_min = time_to_minutes(trip['last'])
        every = trip['every']
        
        # Check service days around 'now'
        for day_offset in range(-1, 2):
            check_date = now.date() + timedelta(days=day_offset)
            day_str = check_date.strftime("%Y-%m-%d")
            
            if not calendar_runs_on(cal_id, day_str):
                continue
            
            # Generate departures for this service day
            current_min = first_min
            while current_min <= last_min:
                planned_min = current_min
                
                # Calculate expected time
                delay = updates.get((trip_id, day_str))
                if delay is None:
                    # No update, use planned time
                    expected_min = planned_min
                    is_cancelled = False
                elif delay == -1 and (trip_id, day_str) in updates and updates[(trip_id, day_str)] is None:
                    # Cancelled
                    is_cancelled = True
                    expected_min = None
                else:
                    # Has delay
                    expected_min = planned_min + delay
                    is_cancelled = False
                
                # Convert to datetime
                service_day = datetime.strptime(day_str, "%Y-%m-%d")
                planned_dt = service_day + timedelta(minutes=planned_min)
                
                if expected_min is not None:
                    expected_dt = service_day + timedelta(minutes=expected_min)
                else:
                    expected_dt = None
                
                # Check if on board
                if is_cancelled:
                    # Cancelled departures use planned time for board check
                    check_dt = planned_dt
                elif expected_dt is not None:
                    check_dt = expected_dt
                else:
                    check_dt = planned_dt
                
                if check_dt > now and (check_dt - now).total_seconds() <= within * 60:
                    departures.append({
                        'line': line,
                        'trip': trip_id,
                        'day': day_str,
                        'planned_min': planned_min,
                        'planned_dt': planned_dt,
                        'expected_min': expected_min,
                        'is_cancelled': is_cancelled
                    })
                
                current_min += every
    
    # Sort departures
    departures.sort(key=lambda d: (
        d['planned_dt'],
        d['line'],
        d['trip'],
        d['day']
    ))
    
    # Filter by per_line
    line_counts = {}
    result = []
    
    for dep in departures:
        line = dep['line']
        
        if dep['is_cancelled']:
            # Cancelled departures are always kept
            result.append(dep)
        else:
            # Non-cancelled departures count toward per_line
            if line_counts.get(line, 0) < per_line:
                result.append(dep)
                line_counts[line] = line_counts.get(line, 0) + 1
    
    # Format output
    output = []
    for dep in result:
        planned_time = minutes_to_time(dep['planned_min'])
        if dep['is_cancelled']:
            expected_time = None
        else:
            expected_time = minutes_to_time(dep['expected_min'] % 1440)
        
        output.append({
            'line': dep['line'],
            'trip': dep['trip'],
            'day': dep['day'],
            'planned': planned_time,
            'expected': expected_time
        })
    
    return output
