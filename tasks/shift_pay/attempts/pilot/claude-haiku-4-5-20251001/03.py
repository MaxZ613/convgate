import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from collections import defaultdict

def solve(data):
    site = data["site"]
    rules = data["rules"]
    employees = data["employees"]
    shifts = data["shifts"]
    
    # Parse UTC offset
    offset_str = site["utc_offset"]
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    utc_offset = timedelta(hours=sign*hours, minutes=sign*minutes)
    
    # Parse holidays
    holidays = set(site["holidays"])
    
    # Create employee map
    employee_rates = {emp["id"]: emp["rate"] for emp in employees}
    
    # Process shifts
    week_data = defaultdict(lambda: defaultdict(lambda: {"paid_minutes": 0, "overtime_minutes": 0, "pay": Decimal(0)}))
    
    # Group shifts by employee and week
    shift_list = []
    for shift in shifts:
        emp_id = shift["employee"]
        start_utc = datetime.fromisoformat(shift["start"].replace('Z', '+00:00'))
        end_utc = datetime.fromisoformat(shift["end"].replace('Z', '+00:00'))
        
        # Convert to site time
        start_site = start_utc.astimezone(timezone(utc_offset)).replace(tzinfo=None)
        end_site = end_utc.astimezone(timezone(utc_offset)).replace(tzinfo=None)
        
        shift_list.append((emp_id, start_utc, end_utc, start_site, end_site))
    
    # Sort shifts by employee and start time
    shift_list.sort(key=lambda x: (x[0], x[1]))
    
    # Group by employee
    shifts_by_emp = defaultdict(list)
    for emp_id, start_utc, end_utc, start_site, end_site in shift_list:
        shifts_by_emp[emp_id].append((start_utc, end_utc, start_site, end_site))
    
    # Process each employee's shifts
    for emp_id in employee_rates:
        rate_cents_per_hour = employee_rates[emp_id]
        rate_cents_per_min = Decimal(rate_cents_per_hour) / Decimal(60)
        
        emp_shifts = shifts_by_emp.get(emp_id, [])
        
        # Track paid minutes per week for overtime calculation
        week_paid_minutes = defaultdict(list)  # week -> [(minute_data)]
        
        for start_utc, end_utc, start_site, end_site in emp_shifts:
            total_minutes = int((end_utc - start_utc).total_seconds() / 60)
            
            # Calculate break
            break_minutes = 0
            if total_minutes > rules["break_after"]:
                break_minutes = rules["break_minutes"]
            
            paid_minutes_total = total_minutes - break_minutes
            
            # Distribute paid minutes across days/weeks
            current_utc = start_utc
            current_site = start_site
            remaining_paid = paid_minutes_total
            minutes_before_break = total_minutes - break_minutes
            
            while remaining_paid > 0:
                # Get week start (Sunday) in site time
                week_start_site = current_site.replace(hour=0, minute=0, second=0, microsecond=0)
                days_since_sunday = (week_start_site.weekday() + 1) % 7
                week_start_site = week_start_site - timedelta(days=days_since_sunday)
                week_key = week_start_site.strftime("%Y-%m-%d")
                
                # Get end of day in site time
                end_of_day = current_site.replace(hour=23, minute=59, second=59, microsecond=0)
                
                # Determine how many minutes we can process today
                minutes_today = int((end_of_day - current_site).total_seconds() / 60) + 1
                minutes_to_process = min(remaining_paid, minutes_today)
                
                # Check if this day is a holiday
                day_key = current_site.strftime("%Y-%m-%d")
                is_holiday = day_key in holidays
                
                # Distribute minutes for this day
                for i in range(minutes_to_process):
                    minute_time = current_site + timedelta(minutes=i)
                    hour = minute_time.hour
                    
                    # Determine if night time (22:00 to 06:00)
                    is_night = hour >= 22 or hour < 6
                    
                    minute_info = {
                        "is_holiday": is_holiday,
                        "is_night": is_night,
                        "is_overtime": False,  # Will be determined later
                        "time": minute_time
                    }
                    week_paid_minutes[week_key].append(minute_info)
                
                current_site = end_of_day + timedelta(minutes=1)
                current_utc = current_utc + timedelta(minutes=minutes_to_process)
                remaining_paid -= minutes_to_process
        
        # Calculate overtime and pay for each week
        for week_key, minutes in week_paid_minutes.items():
            paid_min_count = 0
            overtime_min_count = 0
            total_pay = Decimal(0)
            
            holiday_minutes = sum(1 for m in minutes if m["is_holiday"])
            regular_limit = rules["weekly_limit"]
            
            for minute_info in minutes:
                if minute_info["is_holiday"]:
                    # Holiday minutes don't count toward regular/overtime
                    extra_percent = rules["holiday_percent"]
                else:
                    paid_min_count += 1
                    if paid_min_count > regular_limit:
                        minute_info["is_overtime"] = True
                        overtime_min_count += 1
                    
                    # Determine extra percent
                    extra_percent = 0
                    if minute_info["is_night"]:
                        extra_percent = max(extra_percent, rules["night_percent"])
                    if minute_info["is_overtime"]:
                        extra_percent = max(extra_percent, rules["overtime_percent"])
                    if minute_info["is_holiday"]:
                        extra_percent = max(extra_percent, rules["holiday_percent"])
                
                # Calculate pay for this minute
                base_pay = rate_cents_per_min
                extra_pay = base_pay * Decimal(extra_percent) / Decimal(100)
                minute_pay = base_pay + extra_pay
                total_pay += minute_pay
            
            week_data[week_key][emp_id]["paid_minutes"] = len(minutes)
            week_data[week_key][emp_id]["overtime_minutes"] = overtime_min_count
            week_data[week_key][emp_id]["pay"] = total_pay
    
    # Build output
    result = []
    for week_key in sorted(week_data.keys()):
        for emp_id in sorted(week_data[week_key].keys(), key=lambda x: (len(x), x)):
            data_dict = week_data[week_key][emp_id]
            if data_dict["paid_minutes"] > 0:
                pay_cents = int(data_dict["pay"].quantize(Decimal('1'), rounding=ROUND_HALF_UP))
                result.append({
                    "week": week_key,
                    "employee": emp_id,
                    "paid_minutes": data_dict["paid_minutes"],
                    "overtime_minutes": data_dict["overtime_minutes"],
                    "pay": pay_cents
                })
    
    return result
