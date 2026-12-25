import json
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from collections import defaultdict

def solve(data):
    site = data['site']
    rules = data['rules']
    employees = data['employees']
    shifts = data['shifts']
    
    utc_offset = parse_offset(site['utc_offset'])
    holidays = set(site['holidays'])
    break_after = rules['break_after']
    break_minutes = rules['break_minutes']
    weekly_limit = rules['weekly_limit']
    night_percent = rules['night_percent']
    overtime_percent = rules['overtime_percent']
    holiday_percent = rules['holiday_percent']
    
    # Create employee map
    employee_map = {emp['id']: emp['rate'] for emp in employees}
    
    # Group shifts by employee and week
    weekly_shifts = defaultdict(lambda: defaultdict(list))
    
    for shift in shifts:
        emp_id = shift['employee']
        start_utc = datetime.fromisoformat(shift['start'].replace('Z', '+00:00'))
        end_utc = datetime.fromisoformat(shift['end'].replace('Z', '+00:00'))
        
        # Convert to site time
        start_site = start_utc + utc_offset
        end_site = end_utc + utc_offset
        
        # Determine which weeks this shift spans
        current = start_site
        while current < end_site:
            week_start = get_week_start(current)
            week_end = week_start + timedelta(days=7)
            
            # Clip shift to this week
            shift_start = max(current, week_start)
            shift_end = min(end_site, week_end)
            
            weekly_shifts[emp_id][week_start.strftime('%Y-%m-%d')].append({
                'start': shift_start,
                'end': shift_end,
                'utc_start': start_utc,
                'utc_end': end_utc
            })
            
            current = week_end
    
    # Calculate pay for each employee and week
    results = []
    
    for emp_id in sorted(employee_map.keys()):
        rate = employee_map[emp_id]
        
        for week_str in sorted(weekly_shifts[emp_id].keys()):
            week_shifts = weekly_shifts[emp_id][week_str]
            
            # Sort by start time
            week_shifts.sort(key=lambda s: s['start'])
            
            # Calculate paid minutes and overtime
            paid_minutes = 0
            holiday_paid_minutes = 0
            overtime_minutes = 0
            total_pay = Decimal(0)
            
            for shift in week_shifts:
                start = shift['start']
                end = shift['end']
                duration = int((end - start).total_seconds() / 60)
                
                # Calculate break
                if duration > break_after:
                    paid_duration = duration - break_minutes
                    break_start = end - timedelta(minutes=break_minutes)
                else:
                    paid_duration = duration
                    break_start = end
                
                # Iterate through paid minutes
                current = start
                shift_paid = 0
                while current < end:
                    if current >= break_start:
                        current += timedelta(minutes=1)
                        continue
                    
                    minute_date = current.strftime('%Y-%m-%d')
                    is_holiday = minute_date in holidays
                    is_night = is_night_minute(current)
                    
                    # Determine if overtime
                    if is_holiday:
                        is_overtime = False
                        holiday_paid_minutes += 1
                    else:
                        is_overtime = (paid_minutes + shift_paid) >= weekly_limit
                        overtime_minutes += is_overtime
                    
                    paid_minutes += 1
                    shift_paid += 1
                    
                    # Calculate pay for this minute
                    base = Decimal(rate) / Decimal(60)
                    extra_percent = 0
                    
                    if is_holiday:
                        extra_percent = holiday_percent
                    elif is_overtime:
                        extra_percent = overtime_percent
                    
                    if is_night and not is_holiday:
                        extra_percent = max(extra_percent, night_percent)
                    
                    minute_pay = base * (1 + Decimal(extra_percent) / Decimal(100))
                    total_pay += minute_pay
                    
                    current += timedelta(minutes=1)
            
            if paid_minutes > 0:
                # Round to cents
                pay_cents = int(total_pay.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
                
                results.append({
                    'week': week_str,
                    'employee': emp_id,
                    'paid_minutes': paid_minutes,
                    'overtime_minutes': overtime_minutes,
                    'pay': pay_cents
                })
    
    # Sort results
    results.sort(key=lambda r: (r['week'], custom_sort_key(r['employee'])))
    
    return results

def parse_offset(offset_str):
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return timedelta(hours=sign*hours, minutes=sign*minutes)

def get_week_start(dt):
    # Sunday is day 0
    days_since_sunday = (dt.weekday() + 1) % 7
    return (dt - timedelta(days=days_since_sunday)).replace(hour=0, minute=0, second=0, microsecond=0)

def is_night_minute(dt):
    hour = dt.hour
    return hour >= 22 or hour < 6

def custom_sort_key(s):
    # Digits before letters, shorter before longer
    return (len(s), s)
