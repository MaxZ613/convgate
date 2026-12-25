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
    weekly_data = defaultdict(lambda: defaultdict(list))  # week -> employee -> list of shifts
    
    for shift in shifts:
        emp_id = shift["employee"]
        start_utc = parse_datetime(shift["start"])
        end_utc = parse_datetime(shift["end"])
        
        # Convert to site time
        start_site = start_utc + utc_offset
        end_site = end_utc + utc_offset
        
        # Split shift by weeks
        current = start_site
        while current < end_site:
            week_start = get_week_start(current)
            week_end = week_start + timedelta(days=7)
            shift_end_in_week = min(end_site, week_end)
            
            weekly_data[week_start.strftime("%Y-%m-%d")][emp_id].append(
                (current, shift_end_in_week, start_utc, end_utc)
            )
            
            current = shift_end_in_week
    
    results = []
    
    for week_str in sorted(weekly_data.keys()):
        for emp_id in sorted(weekly_data[week_str].keys(), key=lambda x: (len(x), x)):
            week_shifts = weekly_data[week_str][emp_id]
            
            # Calculate paid minutes and breakdown
            paid_minutes = 0
            overtime_minutes = 0
            total_pay = Decimal(0)
            rate_cents_per_minute = Decimal(employee_rates[emp_id]) / Decimal(60)
            
            regular_minutes_used = 0
            
            for shift_start_site, shift_end_site, start_utc, end_utc in week_shifts:
                total_shift_minutes = int((shift_end_site - shift_start_site).total_seconds() / 60)
                
                # Calculate break
                if total_shift_minutes > break_after:
                    break_start = shift_end_site - timedelta(minutes=break_minutes)
                    paid_minutes_in_shift = total_shift_minutes - break_minutes
                else:
                    break_start = shift_end_site
                    paid_minutes_in_shift = total_shift_minutes
                
                paid_minutes += paid_minutes_in_shift
                
                # Determine if on holiday
                shift_date = shift_start_site.strftime("%Y-%m-%d")
                on_holiday = shift_date in holidays
                
                # Process each paid minute
                current_minute = shift_start_site
                minutes_in_shift = 0
                
                while minutes_in_shift < paid_minutes_in_shift:
                    if current_minute >= break_start and current_minute < shift_end_site:
                        current_minute += timedelta(minutes=1)
                        continue
                    
                    # This minute is paid
                    is_night = (22 <= current_minute.hour < 24) or (0 <= current_minute.hour < 6)
                    
                    # Determine applicable percentage
                    if on_holiday:
                        applicable_percent = holiday_percent
                    else:
                        if regular_minutes_used < weekly_limit:
                            applicable_percent = night_percent if is_night else 0
                            regular_minutes_used += 1
                        else:
                            applicable_percent = max(overtime_percent, night_percent if is_night else 0)
                            overtime_minutes += 1
                    
                    minute_pay = rate_cents_per_minute * (Decimal(1) + Decimal(applicable_percent) / Decimal(100))
                    total_pay += minute_pay
                    
                    current_minute += timedelta(minutes=1)
                    minutes_in_shift += 1
            
            # Round to cents
            pay_cents = int(total_pay.quantize(Decimal(1), rounding=ROUND_HALF_UP))
            
            if paid_minutes > 0:
                results.append({
                    "week": week_str,
                    "employee": emp_id,
                    "paid_minutes": paid_minutes,
                    "overtime_minutes": overtime_minutes,
                    "pay": pay_cents
                })
    
    return results

def parse_offset(offset_str):
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return timedelta(hours=sign*hours, minutes=sign*minutes)

def parse_datetime(dt_str):
    return datetime.fromisoformat(dt_str.replace('Z', '+00:00'))

def get_week_start(dt):
    # Sunday of the week containing dt
    days_since_sunday = dt.weekday() + 1  # Monday=0, Sunday=6, so Sunday=0 after adjustment
    if days_since_sunday == 7:
        days_since_sunday = 0
    return (dt - timedelta(days=days_since_sunday)).replace(hour=0, minute=0, second=0, microsecond=0)
