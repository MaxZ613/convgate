import json
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

def solve(data: dict[str, Any]) -> list[dict[str, Any]]:
    site = data["site"]
    rules = data["rules"]
    employees = {emp["id"]: emp["rate"] for emp in data["employees"]}
    shifts = data["shifts"]
    
    # Parse UTC offset
    offset_str = site["utc_offset"]
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    utc_offset = timedelta(hours=sign*hours, minutes=sign*minutes)
    
    # Parse holidays
    holidays = set(site["holidays"])
    
    # Process shifts
    week_data = {}  # (week_sunday, employee) -> {paid_minutes, overtime_minutes, pay}
    
    for shift in sorted(shifts, key=lambda s: s["start"]):
        emp_id = shift["employee"]
        if emp_id not in employees:
            continue
        
        rate = employees[emp_id]
        
        # Parse start and end times
        start_utc = datetime.fromisoformat(shift["start"].replace('Z', '+00:00'))
        end_utc = datetime.fromisoformat(shift["end"].replace('Z', '+00:00'))
        
        # Convert to site time
        start_site = start_utc + utc_offset
        end_site = end_utc + utc_offset
        
        # Calculate break
        total_minutes = int((end_utc - start_utc).total_seconds() / 60)
        break_minutes = 0
        if total_minutes > rules["break_after"]:
            break_minutes = rules["break_minutes"]
        
        paid_minutes = total_minutes - break_minutes
        
        if paid_minutes <= 0:
            continue
        
        # Process each paid minute
        current = start_site
        end_break = end_site - timedelta(minutes=break_minutes)
        
        for _ in range(paid_minutes):
            if current >= end_break:
                break
            
            minute_date = current.date()
            minute_hour = current.hour
            
            # Determine week (Sunday)
            days_since_sunday = minute_date.weekday() + 1  # Monday=0, Sunday=6, so Sunday=0 after adjustment
            if days_since_sunday == 7:
                days_since_sunday = 0
            week_sunday = minute_date - timedelta(days=days_since_sunday)
            
            key = (week_sunday.isoformat(), emp_id)
            if key not in week_data:
                week_data[key] = {"paid": [], "is_holiday": []}
            
            is_holiday = minute_date.isoformat() in holidays
            week_data[key]["paid"].append((current, rate, is_holiday))
            week_data[key]["is_holiday"].append(is_holiday)
            
            current += timedelta(minutes=1)
    
    # Calculate pay for each week/employee
    results = []
    
    for (week_str, emp_id), data_dict in sorted(week_data.items()):
        paid_list = data_dict["paid"]
        is_holiday_list = data_dict["is_holiday"]
        
        total_paid = len(paid_list)
        
        # Calculate overtime
        non_holiday_minutes = sum(1 for ih in is_holiday_list if not ih)
        overtime_minutes = max(0, non_holiday_minutes - rules["weekly_limit"])
        
        # Calculate pay
        total_pay = Decimal(0)
        overtime_count = 0
        regular_count = 0
        
        for idx, (minute_time, rate, is_holiday) in enumerate(paid_list):
            base_pay = Decimal(rate)
            
            # Determine which extra applies
            extra_percent = 0
            
            if is_holiday:
                extra_percent = max(rules["holiday_percent"], rules["night_percent"] if minute_time.hour >= 22 or minute_time.hour < 6 else 0)
            else:
                # Check if overtime
                if regular_count < rules["weekly_limit"]:
                    regular_count += 1
                else:
                    extra_percent = max(extra_percent, rules["overtime_percent"])
                
                # Check if night (22:00 to 06:00)
                hour = minute_time.hour
                if hour >= 22 or hour < 6:
                    extra_percent = max(extra_percent, rules["night_percent"])
            
            minute_pay = base_pay * (Decimal(1) + Decimal(extra_percent) / Decimal(100))
            total_pay += minute_pay
        
        # Round to nearest cent
        total_pay_cents = int((total_pay / 60).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
        
        results.append({
            "week": week_str,
            "employee": emp_id,
            "paid_minutes": total_paid,
            "overtime_minutes": overtime_minutes,
            "pay": total_pay_cents
        })
    
    # Sort results
    results.sort(key=lambda x: (x["week"], custom_sort_key(x["employee"])))
    
    return results

def custom_sort_key(s: str) -> tuple:
    # Digits before letters, shorter before longer
    result = []
    for c in s:
        if c.isdigit():
            result.append((0, c))
        else:
            result.append((1, c))
    return (len(s), result)
