from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
import json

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
    holiday_dates = set(site["holidays"])
    
    # Process shifts
    employee_weeks = {}  # (employee_id, week_start) -> {shifts_data}
    
    for shift in shifts:
        emp_id = shift["employee"]
        start_utc = datetime.fromisoformat(shift["start"].replace('Z', '+00:00'))
        end_utc = datetime.fromisoformat(shift["end"].replace('Z', '+00:00'))
        
        start_site = start_utc + utc_offset
        end_site = end_utc + utc_offset
        
        # Calculate break
        total_minutes = int((end_utc - start_utc).total_seconds() / 60)
        break_minutes = rules["break_minutes"] if total_minutes > rules["break_after"] else 0
        paid_minutes = total_minutes - break_minutes
        
        # Find all weeks this shift spans
        current = start_site
        while current < end_site:
            week_start = current - timedelta(days=current.weekday() + 1) if current.weekday() != 6 else current
            week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)
            
            week_end = week_start + timedelta(days=7)
            
            # Overlap of shift with this week
            overlap_start = max(current, week_start)
            overlap_end = min(end_site, week_end)
            
            # Determine which part is paid
            if break_minutes > 0:
                break_start = end_site - timedelta(minutes=break_minutes)
                paid_end = break_start
            else:
                paid_end = end_site
            
            paid_overlap_start = max(overlap_start, start_site)
            paid_overlap_end = min(overlap_end, paid_end)
            
            if paid_overlap_end > paid_overlap_start:
                week_key = week_start.strftime("%Y-%m-%d")
                if (emp_id, week_key) not in employee_weeks:
                    employee_weeks[(emp_id, week_key)] = []
                
                employee_weeks[(emp_id, week_key)].append({
                    "start": paid_overlap_start,
                    "end": paid_overlap_end,
                    "shift_start": start_site,
                    "shift_end": end_site,
                    "break_start": end_site - timedelta(minutes=break_minutes) if break_minutes > 0 else end_site
                })
            
            current = week_end
    
    # Calculate pay for each employee-week
    result = []
    
    for (emp_id, week_str) in sorted(employee_weeks.keys()):
        week_date = datetime.strptime(week_str, "%Y-%m-%d").date()
        
        # Collect all paid minutes in order
        all_paid_periods = employee_weeks[(emp_id, week_str)]
        all_paid_periods.sort(key=lambda x: x["start"])
        
        total_pay = Decimal(0)
        total_paid_minutes = 0
        overtime_minutes = 0
        
        # Track minutes for overtime calculation (excluding holidays)
        non_holiday_minutes = 0
        
        for period in all_paid_periods:
            current_time = period["start"]
            period_end = period["end"]
            
            while current_time < period_end:
                current_date = current_time.date()
                current_date_str = current_date.strftime("%Y-%m-%d")
                is_holiday = current_date_str in holiday_dates
                
                # Determine if this minute is night time
                hour = current_time.hour
                is_night = hour >= 22 or hour < 6
                
                # Determine which percentage to apply
                if is_holiday:
                    extra_percent = rules["holiday_percent"]
                elif non_holiday_minutes >= rules["weekly_limit"]:
                    extra_percent = rules["overtime_percent"]
                    overtime_minutes += 1
                else:
                    extra_percent = rules["night_percent"] if is_night else 0
                
                # Calculate pay for this minute
                rate_cents_per_minute = Decimal(employees[emp_id]) / Decimal(60)
                minute_pay = rate_cents_per_minute * (Decimal(100 + extra_percent) / Decimal(100))
                total_pay += minute_pay
                
                total_paid_minutes += 1
                if not is_holiday:
                    non_holiday_minutes += 1
                
                current_time += timedelta(minutes=1)
        
        # Round to nearest cent
        final_pay = int(total_pay.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
        
        result.append({
            "week": week_str,
            "employee": emp_id,
            "paid_minutes": total_paid_minutes,
            "overtime_minutes": overtime_minutes,
            "pay": final_pay
        })
    
    # Sort results
    def sort_key(item):
        return (item["week"], item["employee"])
    
    result.sort(key=sort_key)
    
    return result
