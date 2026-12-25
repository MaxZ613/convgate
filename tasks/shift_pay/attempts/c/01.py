import json
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from collections import defaultdict

def solve(data):
    site = data["site"]
    rules = data["rules"]
    employees = {emp["id"]: emp["rate"] for emp in data["employees"]}
    shifts = data["shifts"]
    
    utc_offset = parse_offset(site["utc_offset"])
    holidays = set(site["holidays"])
    
    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_percent = rules["night_percent"]
    overtime_percent = rules["overtime_percent"]
    holiday_percent = rules["holiday_percent"]
    
    # Group shifts by employee
    emp_shifts = defaultdict(list)
    for shift in shifts:
        emp_shifts[shift["employee"]].append(shift)
    
    # Sort shifts by start time for each employee
    for emp_id in emp_shifts:
        emp_shifts[emp_id].sort(key=lambda s: s["start"])
    
    # Process each employee
    week_data = defaultdict(lambda: defaultdict(lambda: {"paid_minutes": 0, "overtime_minutes": 0, "pay": Decimal(0)}))
    
    for emp_id, rate in employees.items():
        shifts_list = emp_shifts[emp_id]
        
        # Track paid minutes per week for overtime calculation
        week_paid = defaultdict(int)
        
        for shift in shifts_list:
            start_utc = datetime.fromisoformat(shift["start"].replace('Z', '+00:00'))
            end_utc = datetime.fromisoformat(shift["end"].replace('Z', '+00:00'))
            
            start_site = start_utc + utc_offset
            end_site = end_utc + utc_offset
            
            # Calculate paid minutes (excluding break)
            total_minutes = int((end_utc - start_utc).total_seconds() / 60)
            
            if total_minutes > break_after:
                paid_minutes_count = total_minutes - break_minutes
                break_start = end_site - timedelta(minutes=break_minutes)
            else:
                paid_minutes_count = total_minutes
                break_start = end_site
            
            # Iterate through each minute of the shift
            current_minute = start_site
            end_minute = end_site
            
            while current_minute < end_minute:
                if current_minute >= break_start:
                    # This minute is in the break
                    current_minute += timedelta(minutes=1)
                    continue
                
                # This is a paid minute
                week_key = get_week_start(current_minute)
                date_key = current_minute.date().isoformat()
                
                is_holiday = date_key in holidays
                is_night = is_night_time(current_minute)
                
                # Determine if this is overtime
                is_overtime = False
                if not is_holiday:
                    if week_paid[week_key] >= weekly_limit:
                        is_overtime = True
                    week_paid[week_key] += 1
                
                # Calculate pay for this minute
                rate_per_minute = Decimal(rate) / Decimal(60)
                extra_percent = 0
                
                if is_holiday:
                    extra_percent = holiday_percent
                elif is_overtime:
                    extra_percent = max(extra_percent, overtime_percent)
                
                if is_night:
                    extra_percent = max(extra_percent, night_percent)
                
                minute_pay = rate_per_minute * (1 + Decimal(extra_percent) / Decimal(100))
                
                week_data[week_key][emp_id]["paid_minutes"] += 1
                if is_overtime:
                    week_data[week_key][emp_id]["overtime_minutes"] += 1
                week_data[week_key][emp_id]["pay"] += minute_pay
                
                current_minute += timedelta(minutes=1)
    
    # Build result
    result = []
    for week in sorted(week_data.keys()):
        for emp_id in sorted(week_data[week].keys(), key=lambda x: (len(x), x)):
            data_point = week_data[week][emp_id]
            if data_point["paid_minutes"] > 0:
                pay_cents = int(data_point["pay"].quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
                result.append({
                    "week": week,
                    "employee": emp_id,
                    "paid_minutes": data_point["paid_minutes"],
                    "overtime_minutes": data_point["overtime_minutes"],
                    "pay": pay_cents
                })
    
    return result

def parse_offset(offset_str):
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return timedelta(hours=sign*hours, minutes=sign*minutes)

def get_week_start(dt):
    # Get Sunday of the week containing dt
    days_since_sunday = (dt.weekday() + 1) % 7
    week_start = dt - timedelta(days=days_since_sunday)
    return week_start.date().isoformat()

def is_night_time(dt):
    hour = dt.hour
    return hour >= 22 or hour < 6
