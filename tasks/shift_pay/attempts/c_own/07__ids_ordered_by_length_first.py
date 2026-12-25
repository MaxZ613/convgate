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
    
    # Build employee map
    employee_map = {emp["id"]: emp["rate"] for emp in employees}
    
    # Group shifts by employee and week
    weekly_shifts = defaultdict(lambda: defaultdict(list))
    
    for shift in shifts:
        emp_id = shift["employee"]
        start_utc = datetime.fromisoformat(shift["start"].replace("Z", "+00:00"))
        end_utc = datetime.fromisoformat(shift["end"].replace("Z", "+00:00"))
        
        # Convert to site time
        start_site = start_utc + utc_offset
        end_site = end_utc + utc_offset
        
        if end_site - start_site > timedelta(minutes=break_after):
            end_site -= timedelta(minutes=break_minutes)
        # Determine which weeks this shift spans
        week_starts = set()
        current = start_site
        while current < end_site:
            week_start = get_week_start(current)
            week_starts.add(week_start)
            current = week_start + timedelta(days=7)
        
        for week_start in week_starts:
            week_end = week_start + timedelta(days=7)
            # Clip shift to this week
            shift_start = max(start_site, week_start)
            shift_end = min(end_site, week_end)
            if shift_start < shift_end:
                weekly_shifts[emp_id][week_start.date()].append((shift_start, shift_end))
    
    # Calculate pay
    results = []
    
    for emp_id in sorted(employee_map.keys(), key=lambda x: (len(x), x)):
        rate_cents_per_hour = employee_map[emp_id]
        
        for week_date in sorted(weekly_shifts[emp_id].keys()):
            shifts_in_week = weekly_shifts[emp_id][week_date]
            
            # Calculate paid minutes and details
            paid_minute_details = []  # (start_site_time, duration_minutes, is_holiday)
            
            for shift_start, shift_end in shifts_in_week:
                total_minutes = int((shift_end - shift_start).total_seconds() / 60)
                
                if False:
                    paid_minutes = total_minutes - break_minutes
                    break_start = shift_end - timedelta(minutes=break_minutes)
                else:
                    paid_minutes = total_minutes
                    break_start = shift_end
                
                # Track paid minutes with times
                current = shift_start
                remaining_paid = paid_minutes
                
                while remaining_paid > 0:
                    if current >= break_start and current < shift_end:
                        # In break
                        current += timedelta(minutes=1)
                        continue
                    
                    minute_end = current + timedelta(minutes=1)
                    if minute_end > break_start and current < break_start and break_start < shift_end:
                        # Skip break
                        current = break_start
                        continue
                    
                    is_holiday = current.date().isoformat() in holidays
                    paid_minute_details.append((current, is_holiday))
                    current += timedelta(minutes=1)
                    remaining_paid -= 1
            
            if not paid_minute_details:
                continue
            
            # Sort by time
            paid_minute_details.sort(key=lambda x: x[0])
            
            total_paid_minutes = len(paid_minute_details)
            
            # Calculate overtime
            non_holiday_paid = sum(1 for _, is_hol in paid_minute_details if not is_hol)
            overtime_minutes = max(0, non_holiday_paid - weekly_limit)
            
            # Calculate pay
            pay_cents = Decimal(0)
            non_holiday_count = 0
            
            for minute_time, is_holiday in paid_minute_details:
                base_pay = Decimal(rate_cents_per_hour)
                extra_percent = 0
                
                if is_holiday:
                    extra_percent = holiday_percent
                else:
                    if non_holiday_count >= weekly_limit:
                        extra_percent = max(extra_percent, overtime_percent)
                    non_holiday_count += 1
                
                # Check night time
                hour = minute_time.hour
                if hour >= 22 or hour < 6:
                    extra_percent = max(extra_percent, night_percent)
                
                pay_cents += base_pay * (1 + Decimal(extra_percent) / Decimal(100))
            
            # Round to cents
            pay_cents_rounded = int((pay_cents / 60).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
            
            results.append({
                "week": week_date.isoformat(),
                "employee": emp_id,
                "paid_minutes": total_paid_minutes,
                "overtime_minutes": overtime_minutes,
                "pay": pay_cents_rounded
            })
    
    # Sort results
    results.sort(key=lambda x: (x["week"], len(x["employee"]), x["employee"]))
    
    return results

def parse_offset(offset_str):
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return timedelta(hours=sign*hours, minutes=sign*minutes)

def get_week_start(dt):
    # Return the Sunday of the week containing dt
    days_since_sunday = (dt.weekday() + 1) % 7
    return (dt - timedelta(days=days_since_sunday)).replace(hour=0, minute=0, second=0, microsecond=0)
