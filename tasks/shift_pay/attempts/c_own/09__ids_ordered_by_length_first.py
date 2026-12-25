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
    
    employee_map = {e["id"]: e["rate"] for e in employees}
    
    # Group shifts by employee and week
    weekly_data = defaultdict(list)  # (week_date, employee_id) -> list of shifts
    
    for shift in shifts:
        emp_id = shift["employee"]
        start_utc = datetime.fromisoformat(shift["start"].replace("Z", "+00:00"))
        end_utc = datetime.fromisoformat(shift["end"].replace("Z", "+00:00"))
        
        # Convert to site time
        start_site = start_utc + utc_offset
        end_site = end_utc + utc_offset
        
        # Split shift by weeks
        current = start_site
        while current < end_site:
            week_start = get_week_start(current)
            week_end = week_start + timedelta(days=7)
            
            shift_end = min(end_site, week_end)
            
            weekly_data[(week_start.strftime("%Y-%m-%d"), emp_id)].append({
                "start": current,
                "end": shift_end,
                "original_start": start_site,
                "original_end": end_site
            })
            
            current = shift_end
    
    results = []
    
    # Process each week and employee
    for (week_str, emp_id), week_shifts in sorted(weekly_data.items()):
        rate = employee_map[emp_id]
        
        # Reconstruct full shifts for processing
        full_shifts = []
        for ws in week_shifts:
            full_shifts.append((ws["original_start"], ws["original_end"]))
        full_shifts = list(set(full_shifts))  # Remove duplicates
        full_shifts.sort()
        
        paid_minutes_total = 0
        overtime_minutes = 0
        total_pay = Decimal(0)
        
        minute_earnings = []  # (timestamp, earnings_in_cents, is_holiday, is_overtime_candidate)
        
        for start_site, end_site in full_shifts:
            duration = int((end_site - start_site).total_seconds() // 60)
            
            # Calculate break
            break_minutes = 0
            if duration > rules["break_after"]:
                break_minutes = rules["break_minutes"]
            
            paid_duration = duration - break_minutes
            
            # Iterate through each minute
            current_minute = start_site
            minute_in_shift = 0
            
            while minute_in_shift < duration:
                if minute_in_shift >= duration - break_minutes or get_week_start(current_minute).strftime("%Y-%m-%d") != week_str:
                    # This is a break minute
                    minute_in_shift += 1
                    current_minute += timedelta(minutes=1)
                    continue
                
                day_str = current_minute.strftime("%Y-%m-%d")
                is_holiday = day_str in holidays
                hour = current_minute.hour
                is_night = hour >= 22 or hour < 6
                
                minute_earnings.append({
                    "timestamp": current_minute,
                    "is_holiday": is_holiday,
                    "is_night": is_night
                })
                
                minute_in_shift += 1
                current_minute += timedelta(minutes=1)
        
        # Sort by timestamp to maintain order
        minute_earnings.sort(key=lambda x: x["timestamp"])
        
        # Calculate overtime
        non_holiday_minutes = 0
        for i, me in enumerate(minute_earnings):
            if not me["is_holiday"]:
                non_holiday_minutes += 1
                if non_holiday_minutes > rules["weekly_limit"]:
                    me["is_overtime"] = True
                else:
                    me["is_overtime"] = False
            else:
                me["is_overtime"] = False
        
        paid_minutes_total = len(minute_earnings)
        overtime_minutes = sum(1 for me in minute_earnings if me["is_overtime"])
        
        # Calculate pay
        for me in minute_earnings:
            base_rate = Decimal(rate)
            
            percent = 0
            if me["is_holiday"]:
                percent = max(percent, rules["holiday_percent"])
            if me["is_night"]:
                percent = max(percent, rules["night_percent"])
            if me["is_overtime"]:
                percent = max(percent, rules["overtime_percent"])
            
            earnings = base_rate * (1 + Decimal(percent) / Decimal(100))
            total_pay += earnings
        
        if paid_minutes_total > 0:
            pay_cents = int((total_pay / 60).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
            results.append({
                "week": week_str,
                "employee": emp_id,
                "paid_minutes": paid_minutes_total,
                "overtime_minutes": overtime_minutes,
                "pay": pay_cents
            })
    
    # Sort results
    results.sort(key=lambda x: (x["week"], sort_key_employee(x["employee"])))
    
    return results

def parse_offset(offset_str):
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return timedelta(hours=sign*hours, minutes=sign*minutes)

def get_week_start(dt):
    # Get the Sunday of the week containing dt
    days_since_sunday = dt.weekday() + 1  # Monday is 0, Sunday is 6
    if days_since_sunday == 7:
        days_since_sunday = 0
    return (dt - timedelta(days=days_since_sunday)).replace(hour=0, minute=0, second=0, microsecond=0)

def sort_key_employee(emp_id):
    # Digits before letters, shorter before longer
    return (len(emp_id), emp_id)
