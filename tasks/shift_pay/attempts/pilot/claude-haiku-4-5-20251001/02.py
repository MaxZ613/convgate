import json
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from collections import defaultdict

def solve(data):
    site = data["site"]
    rules = data["rules"]
    employees = {emp["id"]: emp["rate"] for emp in data["employees"]}
    shifts = data["shifts"]
    
    # Parse UTC offset
    offset_str = site["utc_offset"]
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    utc_offset = timedelta(hours=sign * hours, minutes=sign * minutes)
    
    # Parse holidays
    holidays = set(site["holidays"])
    
    # Process each shift
    employee_weeks = defaultdict(lambda: defaultdict(list))  # employee_id -> week -> list of (start_local, end_local, paid_minutes)
    
    for shift in shifts:
        emp_id = shift["employee"]
        start_utc = datetime.fromisoformat(shift["start"].replace('Z', '+00:00'))
        end_utc = datetime.fromisoformat(shift["end"].replace('Z', '+00:00'))
        
        # Convert to site time
        start_local = start_utc + utc_offset
        end_local = end_utc + utc_offset
        
        # Calculate total minutes and break
        total_minutes = int((end_utc - start_utc).total_seconds() / 60)
        break_minutes = rules["break_minutes"] if total_minutes > rules["break_after"] else 0
        paid_minutes = total_minutes - break_minutes
        
        # Break is at the end of the shift
        if break_minutes > 0:
            break_start = end_local - timedelta(minutes=break_minutes)
        else:
            break_start = end_local
        
        # Split shift by weeks and days, tracking paid minutes with their timestamps
        current = start_local
        while current < end_local:
            # Determine the week (Sunday)
            week_start = current - timedelta(days=current.weekday() + 1)
            week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)
            week_end = week_start + timedelta(days=7)
            
            # Determine the day
            day_start = current.replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            
            # Find the end of this chunk (minimum of shift end, day end, week end)
            chunk_end = min(end_local, day_end, week_end)
            
            # Collect paid minutes in this chunk
            chunk_current = current
            while chunk_current < chunk_end:
                if chunk_current < break_start:
                    # This minute is paid
                    employee_weeks[emp_id][week_start.strftime("%Y-%m-%d")].append({
                        "time": chunk_current,
                        "is_paid": True
                    })
                chunk_current += timedelta(minutes=1)
            
            current = chunk_end
    
    # Calculate pay for each employee and week
    result = []
    
    for emp_id in sorted(employees.keys(), key=lambda x: (len(x), x)):
        for week_str in sorted(employee_weeks[emp_id].keys()):
            minutes_list = employee_weeks[emp_id][week_str]
            
            if not minutes_list:
                continue
            
            paid_minutes_total = 0
            overtime_minutes = 0
            pay_cents = Decimal(0)
            
            rate_cents_per_minute = Decimal(employees[emp_id]) / Decimal(60)
            
            for entry in minutes_list:
                minute_time = entry["time"]
                day_str = minute_time.strftime("%Y-%m-%d")
                is_holiday = day_str in holidays
                
                # Determine if night time
                hour = minute_time.hour
                is_night = hour >= 22 or hour < 6
                
                # Determine if overtime
                is_overtime = paid_minutes_total >= rules["weekly_limit"]
                
                # Holiday minutes don't count towards weekly limit
                if not is_holiday:
                    if is_overtime:
                        overtime_minutes += 1
                    paid_minutes_total += 1
                
                # Calculate extra percentage
                extra_percent = 0
                if is_holiday:
                    extra_percent = max(extra_percent, rules["holiday_percent"])
                if is_night:
                    extra_percent = max(extra_percent, rules["night_percent"])
                if is_overtime and not is_holiday:
                    extra_percent = max(extra_percent, rules["overtime_percent"])
                
                # Calculate pay for this minute
                minute_pay = rate_cents_per_minute * (1 + Decimal(extra_percent) / Decimal(100))
                pay_cents += minute_pay
            
            # Round to nearest cent (ROUND_HALF_UP)
            pay_cents_rounded = int(pay_cents.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
            
            result.append({
                "week": week_str,
                "employee": emp_id,
                "paid_minutes": paid_minutes_total,
                "overtime_minutes": overtime_minutes,
                "pay": pay_cents_rounded
            })
    
    # Sort by week, then by employee
    result.sort(key=lambda x: (x["week"], len(x["employee"]), x["employee"]))
    
    return result
