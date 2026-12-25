from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
import json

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
    
    employee_map = {emp["id"]: emp["rate"] for emp in employees}
    
    # Group shifts by employee and week
    weekly_data = {}  # (employee, week) -> list of (start_utc, end_utc)
    
    for shift in shifts:
        emp_id = shift["employee"]
        start_utc = datetime.fromisoformat(shift["start"].replace('Z', '+00:00'))
        end_utc = datetime.fromisoformat(shift["end"].replace('Z', '+00:00'))
        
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
            
            # Convert back to UTC for storage
            shift_start_utc = shift_start - utc_offset
            shift_end_utc = shift_end - utc_offset
            
            key = (emp_id, week_start.strftime('%Y-%m-%d'))
            if key not in weekly_data:
                weekly_data[key] = []
            weekly_data[key].append((shift_start_utc, shift_end_utc, shift_start, shift_end))
            
            current = week_end
    
    result = []
    
    for (emp_id, week_str), week_shifts in sorted(weekly_data.items()):
        rate_cents_per_hour = employee_map[emp_id]
        
        # Sort shifts by start time
        week_shifts.sort(key=lambda x: x[0])
        
        total_paid_minutes = 0
        total_overtime_minutes = 0
        total_pay = Decimal(0)
        
        week_start = datetime.strptime(week_str, '%Y-%m-%d')
        
        for start_utc, end_utc, start_site, end_site in week_shifts:
            duration_minutes = int((end_utc - start_utc).total_seconds() / 60)
            
            # Apply break
            paid_minutes = duration_minutes
            if duration_minutes > break_after:
                paid_minutes -= break_minutes
            
            if paid_minutes <= 0:
                continue
            
            total_paid_minutes += paid_minutes
            
            # Determine overtime
            is_overtime = total_paid_minutes > weekly_limit
            
            if is_overtime:
                overtime_in_shift = max(0, total_paid_minutes - weekly_limit)
                overtime_in_shift = min(overtime_in_shift, paid_minutes)
                total_overtime_minutes += overtime_in_shift
            
            # Calculate pay for this shift's paid minutes
            current = start_site
            end = end_site
            if duration_minutes > break_after:
                end = end_site - timedelta(minutes=break_minutes)
            
            minutes_processed = 0
            while current < end and minutes_processed < paid_minutes:
                minute_start = current
                minute_end = minute_start + timedelta(minutes=1)
                if minute_end > end:
                    minute_end = end
                
                minutes_to_add = int((minute_end - minute_start).total_seconds() / 60)
                
                # Determine if this minute is overtime
                current_total = total_paid_minutes - paid_minutes + minutes_processed
                is_minute_overtime = current_total >= weekly_limit
                
                # Determine percentage
                day_str = minute_start.strftime('%Y-%m-%d')
                is_holiday = day_str in holidays
                is_night = is_night_time(minute_start)
                
                if is_holiday:
                    extra_percent = holiday_percent
                elif is_minute_overtime:
                    extra_percent = overtime_percent
                elif is_night:
                    extra_percent = night_percent
                else:
                    extra_percent = 0
                
                rate_per_minute = Decimal(rate_cents_per_hour) / Decimal(60)
                minute_pay = rate_per_minute * (1 + Decimal(extra_percent) / Decimal(100))
                total_pay += minute_pay * minutes_to_add
                
                minutes_processed += minutes_to_add
                current = minute_end
        
        if total_paid_minutes > 0:
            pay_cents = int(total_pay.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
            result.append({
                "week": week_str,
                "employee": emp_id,
                "paid_minutes": total_paid_minutes,
                "overtime_minutes": total_overtime_minutes,
                "pay": pay_cents
            })
    
    # Sort result
    result.sort(key=lambda x: (x["week"], sort_employee_key(x["employee"])))
    
    return result

def parse_offset(offset_str):
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return timedelta(hours=sign * hours, minutes=sign * minutes)

def get_week_start(dt):
    days_since_sunday = dt.weekday() + 1 if dt.weekday() != 6 else 0
    return (dt - timedelta(days=days_since_sunday)).replace(hour=0, minute=0, second=0, microsecond=0)

def is_night_time(dt):
    hour = dt.hour
    return hour >= 22 or hour < 6

def sort_employee_key(emp_id):
    return tuple((0, c) if c.isdigit() else (1, c) for c in emp_id)
