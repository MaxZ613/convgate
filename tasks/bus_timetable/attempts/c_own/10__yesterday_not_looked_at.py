import json
from datetime import datetime, timedelta
from collections import defaultdict

def solve(data):
    calendars = {cal['id']: cal for cal in data['calendars']}
    exceptions = {(exc['calendar'], exc['day']): exc['runs'] for exc in data['exceptions']}
    holidays = set(data['holidays'])
    trips = {trip['id']: trip for trip in data['trips']}
    updates = {(upd['trip'], upd['day']): upd['delay'] and max(0, upd['delay']) for upd in data['updates']}
    
    now_str = data['now']
    now_dt = datetime.strptime(now_str, "%Y-%m-%d %H:%M")
    now_day = now_dt.strftime("%Y-%m-%d")
    now_minutes = now_dt.hour * 60 + now_dt.minute
    
    within = data['within']
    per_line = data['per_line']
    
    weekday_names = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']
    
    def day_runs(calendar_id, day_str):
        """Check if a calendar runs on a given day"""
        cal = calendars[calendar_id]
        
        # Check exception first
        if (calendar_id, day_str) in exceptions:
            return exceptions[(calendar_id, day_str)]
        
        # Check holiday (counts as Sunday)
        if day_str in holidays and cal['from'] <= day_str <= cal['to']:
            return 'sun' in cal['weekdays']
        
        # Check if in period and on correct weekday
        if cal['from'] <= day_str <= cal['to']:
            day_obj = datetime.strptime(day_str, "%Y-%m-%d")
            weekday = weekday_names[day_obj.weekday()]
            return weekday in cal['weekdays']
        
        return False
    
    def time_to_minutes(time_str):
        """Convert HH:MM to minutes"""
        h, m = map(int, time_str.split(':'))
        return h * 60 + m
    
    def minutes_to_time(minutes):
        """Convert minutes to HH:MM (mod 24 hours for display)"""
        minutes = minutes % (24 * 60)
        h = minutes // 60
        m = minutes % 60
        return f"{h:02d}:{m:02d}"
    
    def get_service_day(calendar_id, check_day_str):
        """Get the service day for a calendar on or before check_day"""
        # Service day is the day the calendar runs on
        check_day = datetime.strptime(check_day_str, "%Y-%m-%d")
        
        # Check if calendar runs on check_day
        if day_runs(calendar_id, check_day_str):
            return check_day_str
        
        # Check previous days
        for i in range(1, 2):  # Look back a bit
            prev_day = (check_day - timedelta(days=i)).strftime("%Y-%m-%d")
            if day_runs(calendar_id, prev_day):
                return prev_day
        
        return None
    
    departures = []
    
    # Generate departures for the current day and next day
    for day_offset in range(2):
        now_minutes = now_dt.hour * 60 + now_dt.minute - day_offset * 24 * 60
        check_day = (now_dt + timedelta(days=day_offset)).strftime("%Y-%m-%d")
        
        for trip_id, trip in trips.items():
            cal_id = trip['calendar']
            line = trip['line']
            
            if not day_runs(cal_id, check_day):
                continue
            
            first_min = time_to_minutes(trip['first'])
            last_min = time_to_minutes(trip['last'])
            every = trip['every']
            
            # Generate all departure times on this service day
            current_min = first_min
            while current_min <= last_min:
                planned_minutes = current_min
                planned_time = minutes_to_time(planned_minutes)
                
                # Check if this departure is within the board window
                delay = updates.get((trip_id, check_day))
                
                if delay is None and (trip_id, check_day) in updates:
                    # Cancelled
                    expected_minutes = None
                else:
                    if delay is not None and delay != 0:
                        expected_minutes = planned_minutes + delay
                    else:
                        expected_minutes = planned_minutes
                
                # Determine if departure is on the board
                is_cancelled = (trip_id, check_day) in updates and updates[(trip_id, check_day)] is None
                
                if is_cancelled:
                    # Cancelled departures use planned time for comparison
                    if planned_minutes > now_minutes and planned_minutes <= now_minutes + within:
                        departures.append({
                            'line': line,
                            'trip': trip_id,
                            'day': check_day,
                            'planned_minutes': planned_minutes,
                            'expected_minutes': None,
                            'planned_time': planned_time,
                            'is_cancelled': True
                        })
                else:
                    exp_min = expected_minutes
                    if exp_min > now_minutes and exp_min <= now_minutes + within:
                        expected_time = minutes_to_time(exp_min) if expected_minutes is not None else None
                        departures.append({
                            'line': line,
                            'trip': trip_id,
                            'day': check_day,
                            'planned_minutes': planned_minutes,
                            'expected_minutes': exp_min,
                            'planned_time': planned_time,
                            'expected_time': expected_time,
                            'is_cancelled': False
                        })
                
                current_min += every
    
    # Sort departures
    departures.sort(key=lambda x: (datetime.fromisoformat(x['day']) + timedelta(minutes=x['planned_minutes']), x['line'], x['trip'], x['day']))
    
    # Apply per_line limit (keep cancelled, don't count them)
    line_counts = defaultdict(int)
    result = []
    
    for dep in departures:
        if dep['is_cancelled']:
            result.append(dep)
        else:
            if line_counts[dep['line']] < per_line:
                result.append(dep)
                line_counts[dep['line']] += 1
    
    # Format output
    output = []
    for dep in result:
        entry = {
            'line': dep['line'],
            'trip': dep['trip'],
            'day': dep['day'],
            'planned': dep['planned_time'],
            'expected': dep.get('expected_time') if not dep['is_cancelled'] else None
        }
        output.append(entry)
    
    return output
