import json
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from collections import defaultdict

def solve(data):
    site = data["site"]
    rules = data["rules"]
    employees = data["employees"]
    shifts = data["shifts"]
    
    utc_offset = parse_offset(site["utc_offset"])
    holidays = set(site["holidays"])
    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_percent = rules["night_percent"]
    overtime_percent = rules["overtime_percent"]
    holiday_percent = rules["holiday_percent"]
    
    employee_rates = {emp["id"]: emp["rate"] for emp in employees}
    
    # Group shifts by employee and week
    weekly_data = defaultdict(lambda: defaultdict(list))
    
    for shift in shifts:
        emp_id = shift["employee"]
        start_utc = datetime.fromisoformat(shift["start"].replace("Z", "+00:00"))
        end_utc = datetime.fromisoformat(shift["end"].replace("Z", "+00:00"))
        
        # Convert to site time
        start_site = start_utc + utc_offset
        end_site = end_utc + utc_offset
        
        # Calculate paid minutes and their details
        total_minutes = int((end_utc - start_utc).total_seconds() / 60)
        
        if total_minutes > break_after:
            paid_minutes = total_minutes - break_minutes
            break_start = end_site - timedelta(minutes=break_minutes)
        else:
            paid_minutes = total_minutes
            break_start = end_site
        
        # Iterate through each paid minute
        current = start_site
        end_break = break_start
        
        while current < end_site:
            if current >= end_break:
                # This is a break minute
                current += timedelta(minutes=1)
                continue
            
            # This is a paid minute
            week_start = get_week_start(current)
            day = current.date()
            
            weekly_data[emp_id][week_start].append({
                "time": current,
                "day": day,
                "is_night": is_night_time(current),
                "is_holiday": str(day) in holidays
            })
            
            current += timedelta(minutes=1)
    
    # Calculate pay for each employee and week
    result = []
    
    for emp_id in sorted(employee_rates.keys()):
        if emp_id not in weekly_data:
            continue
        
        for week_str in sorted(weekly_data[emp_id].keys()):
            minutes_data = weekly_data[emp_id][week_str]
            
            if not minutes_data:
                continue
            
            paid_minutes = len(minutes_data)
            
            # Separate holiday and non-holiday minutes
            holiday_minutes = [m for m in minutes_data if m["is_holiday"]]
            regular_minutes = [m for m in minutes_data if not m["is_holiday"]]
            
            # Calculate overtime
            overtime_minutes = max(0, len(regular_minutes) - weekly_limit)
            
            # Calculate pay
            rate = Decimal(employee_rates[emp_id])
            pay = Decimal(0)
            
            for i, minute in enumerate(minutes_data):
                base_pay = rate / 60
                
                if minute["is_holiday"]:
                    extra_percent = holiday_percent
                else:
                    is_overtime = (len([m for m in regular_minutes[:regular_minutes.index(minute) + 1]]) > weekly_limit) if minute in regular_minutes else False
                    if is_overtime:
                        extra_percent = overtime_percent
                    else:
                        extra_percent = 0
                    
                    if minute["is_night"]:
                        extra_percent = max(extra_percent, night_percent)
                
                minute_pay = base_pay * (1 + Decimal(extra_percent) / 100)
                pay += minute_pay
            
            pay_cents = int(pay.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
            
            result.append({
                "week": week_str,
                "employee": emp_id,
                "paid_minutes": paid_minutes,
                "overtime_minutes": overtime_minutes,
                "pay": pay_cents
            })
    
    # Sort by week, then by employee
    result.sort(key=lambda x: (x["week"], sort_employee_key(x["employee"])))
    
    return result

def parse_offset(offset_str):
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return timedelta(hours=sign*hours, minutes=sign*minutes)

def get_week_start(dt):
    # Sunday is day 0 in Python's weekday (Monday is 0)
    # We need ISO weekday where Monday is 1, Sunday is 7
    days_since_sunday = (dt.weekday() + 1) % 7
    week_start = dt - timedelta(days=days_since_sunday)
    return week_start.strftime("%Y-%m-%d")

def is_night_time(dt):
    hour = dt.hour
    return hour >= 22 or hour < 6

def sort_employee_key(emp_id):
    # Digits before letters, shorter before longer
    return (len(emp_id), emp_id)
