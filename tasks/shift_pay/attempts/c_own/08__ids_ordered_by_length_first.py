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
    utc_offset = timedelta(hours=sign*hours, minutes=sign*minutes)
    
    # Parse holidays
    holidays = set(site["holidays"])
    
    # Group shifts by week and employee
    week_employee_shifts = defaultdict(lambda: defaultdict(list))
    week_of = {}
    
    for shift in shifts:
        emp_id = shift["employee"]
        start_utc = datetime.fromisoformat(shift["start"].replace('Z', '+00:00'))
        start_site = start_utc + utc_offset
        
        last = datetime.fromisoformat(shift["end"].replace('Z', '+00:00')) + utc_offset - timedelta(minutes=1)
        for start_site in (start_site, last):
            week_start = start_site - timedelta(days=(start_site.weekday() + 1) % 7)
            week_str = week_start.strftime("%Y-%m-%d")
            week_of[start_site.strftime("%Y-%m-%d")] = week_str
            if shift not in week_employee_shifts[week_str][emp_id]:
                week_employee_shifts[week_str][emp_id].append(shift)
    
    result = []
    
    for week_str in sorted(week_employee_shifts.keys()):
        for emp_id in sorted(week_employee_shifts[week_str].keys(), key=lambda x: (len(x), x)):
            week_shifts = week_employee_shifts[week_str][emp_id]
            # Sort by start time
            week_shifts.sort(key=lambda s: s["start"])
            
            rate = employees[emp_id]
            paid_minutes = 0
            overtime_minutes = 0
            holiday_minutes = 0
            total_pay = Decimal(0)
            
            for shift in week_shifts:
                start_utc = datetime.fromisoformat(shift["start"].replace('Z', '+00:00'))
                end_utc = datetime.fromisoformat(shift["end"].replace('Z', '+00:00'))
                start_site = start_utc + utc_offset
                end_site = end_utc + utc_offset
                
                total_shift_minutes = int((end_utc - start_utc).total_seconds() / 60)
                break_duration = rules["break_minutes"] if total_shift_minutes > rules["break_after"] else 0
                paid_in_shift = total_shift_minutes - break_duration
                
                current = start_site
                end = end_site
                
                for minute_idx in range(paid_in_shift):
                    minutes_left = int((end - current).total_seconds() / 60)
                    # Break is the last break_duration minutes
                    is_in_break = minutes_left <= break_duration
                    
                    if not is_in_break and week_of[current.strftime("%Y-%m-%d")] == week_str:
                        day_str = current.strftime("%Y-%m-%d")
                        hour = current.hour
                        
                        is_holiday = day_str in holidays
                        is_night = hour >= 22 or hour < 6
                        
                        holiday_minutes += is_holiday
                        extra_percent = 0
                        if is_holiday:
                            extra_percent = max(rules["holiday_percent"], rules["night_percent"] if is_night else 0)
                        else:
                            # Only count towards weekly limit if not holiday
                            if paid_minutes - holiday_minutes >= rules["weekly_limit"]:
                                extra_percent = max(extra_percent, rules["overtime_percent"])
                                overtime_minutes += 1
                            if is_night:
                                extra_percent = max(extra_percent, rules["night_percent"])
                        
                        pay_per_minute = Decimal(rate) * (Decimal(1) + Decimal(extra_percent) / Decimal(100))
                        total_pay += pay_per_minute
                        paid_minutes += 1
                    
                    current += timedelta(minutes=1)
            
            if paid_minutes > 0:
                pay_cents = int((total_pay / 60).quantize(Decimal(1), rounding=ROUND_HALF_UP))
                result.append({
                    "week": week_str,
                    "employee": emp_id,
                    "paid_minutes": paid_minutes,
                    "overtime_minutes": overtime_minutes,
                    "pay": pay_cents
                })
    
    return result
