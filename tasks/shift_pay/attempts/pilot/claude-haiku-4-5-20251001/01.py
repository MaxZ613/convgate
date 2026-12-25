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
    employee_shifts = defaultdict(list)
    for shift in shifts:
        employee_shifts[shift["employee"]].append(shift)
    
    # Sort shifts by start time for each employee
    for emp_id in employee_shifts:
        employee_shifts[emp_id].sort(key=lambda s: s["start"])
    
    # Process each employee
    weekly_data = defaultdict(lambda: defaultdict(lambda: {"paid_minutes": 0, "overtime_minutes": 0, "pay": Decimal(0)}))
    
    for emp_id, rate in employees.items():
        shifts_list = employee_shifts.get(emp_id, [])
        
        # Track paid minutes for overtime calculation
        paid_minutes_in_order = []  # List of (week_str, minutes, is_holiday)
        
        for shift in shifts_list:
            start_utc = datetime.fromisoformat(shift["start"].replace("Z", "+00:00"))
            end_utc = datetime.fromisoformat(shift["end"].replace("Z", "+00:00"))
            
            start_site = start_utc + utc_offset
            end_site = end_utc + utc_offset
            
            total_minutes = int((end_utc - start_utc).total_seconds() / 60)
            
            # Calculate break
            if total_minutes > break_after:
                unpaid_break = break_minutes
            else:
                unpaid_break = 0
            
            paid_minutes_total = total_minutes - unpaid_break
            
            # Iterate through each minute of the shift
            current_utc = start_utc
            minute_index = 0
            
            while minute_index < total_minutes:
                # Check if this minute is in the break
                if total_minutes > break_after and minute_index >= total_minutes - unpaid_break:
                    minute_index += 1
                    continue
                
                current_site = current_utc + utc_offset
                date_str = current_site.strftime("%Y-%m-%d")
                week_str = get_week_start(current_site).strftime("%Y-%m-%d")
                
                is_holiday = date_str in holidays
                is_night = is_night_time(current_site)
                
                # Determine which percentage applies
                if is_holiday:
                    extra_percent = holiday_percent
                else:
                    extra_percent = max(
                        night_percent if is_night else 0,
                        0  # overtime will be determined later
                    )
                
                paid_minutes_in_order.append({
                    "week": week_str,
                    "is_holiday": is_holiday,
                    "is_night": is_night,
                    "extra_percent": extra_percent
                })
                
                current_utc += timedelta(minutes=1)
                minute_index += 1
        
        # Calculate overtime and pay
        regular_minutes_used = 0
        
        for idx, minute_data in enumerate(paid_minutes_in_order):
            week_str = minute_data["week"]
            is_holiday = minute_data["is_holiday"]
            is_night = minute_data["is_night"]
            
            if not is_holiday:
                if regular_minutes_used < weekly_limit:
                    regular_minutes_used += 1
                    is_overtime = False
                else:
                    is_overtime = True
            else:
                is_overtime = False
            
            # Determine percentage
            if is_holiday:
                extra_percent = holiday_percent
            elif is_overtime:
                extra_percent = max(overtime_percent, night_percent if is_night else 0)
            else:
                extra_percent = night_percent if is_night else 0
            
            # Calculate pay for this minute
            rate_cents_per_minute = Decimal(rate) / Decimal(60)
            extra_cents = rate_cents_per_minute * Decimal(extra_percent) / Decimal(100)
            minute_pay = rate_cents_per_minute + extra_cents
            
            weekly_data[week_str][emp_id]["paid_minutes"] += 1
            if is_overtime and not is_holiday:
                weekly_data[week_str][emp_id]["overtime_minutes"] += 1
            weekly_data[week_str][emp_id]["pay"] += minute_pay
    
    # Format output
    result = []
    for week_str in sorted(weekly_data.keys()):
        for emp_id in sorted(weekly_data[week_str].keys(), key=lambda x: (len(x), x)):
            data_dict = weekly_data[week_str][emp_id]
            if data_dict["paid_minutes"] > 0:
                pay_cents = int(data_dict["pay"].quantize(Decimal(1), rounding=ROUND_HALF_UP))
                result.append({
                    "week": week_str,
                    "employee": emp_id,
                    "paid_minutes": data_dict["paid_minutes"],
                    "overtime_minutes": data_dict["overtime_minutes"],
                    "pay": pay_cents
                })
    
    return result

def parse_offset(offset_str):
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return timedelta(hours=sign*hours, minutes=sign*minutes)

def get_week_start(dt):
    # Sunday is weekday 6, so we need to go back (weekday + 1) % 7 days
    days_back = (dt.weekday() + 1) % 7
    week_start = dt - timedelta(days=days_back)
    return week_start.replace(hour=0, minute=0, second=0, microsecond=0)

def is_night_time(dt):
    hour = dt.hour
    return hour >= 22 or hour < 6
