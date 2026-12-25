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
    
    employee_rate = {e["id"]: e["rate"] for e in employees}
    
    # Group shifts by employee and week
    weekly_data = defaultdict(lambda: defaultdict(list))
    
    for shift in shifts:
        emp_id = shift["employee"]
        start_utc = datetime.fromisoformat(shift["start"].replace("Z", "+00:00"))
        end_utc = datetime.fromisoformat(shift["end"].replace("Z", "+00:00"))
        
        # Convert to site time
        start_site = start_utc + utc_offset
        end_site = end_utc + utc_offset
        
        # Calculate paid minutes and break
        total_minutes = int((end_utc - start_utc).total_seconds() / 60)
        if total_minutes > break_after:
            paid_minutes = total_minutes - break_minutes
            break_start_offset = paid_minutes
        else:
            paid_minutes = total_minutes
            break_start_offset = total_minutes
        
        # Process each paid minute
        current_utc = start_utc
        minutes_processed = 0
        
        while minutes_processed < paid_minutes:
            # Skip break minutes
            if minutes_processed == break_start_offset:
                current_utc += timedelta(minutes=break_minutes)
                minutes_processed += break_minutes
            
            if minutes_processed >= paid_minutes:
                break
            
            current_site = current_utc + utc_offset
            week_start = get_week_start(current_site)
            day = current_site.strftime("%Y-%m-%d")
            
            weekly_data[emp_id][(week_start, day)].append(current_utc + utc_offset)
            
            current_utc += timedelta(minutes=1)
            minutes_processed += 1
    
    # Calculate pay for each employee and week
    result = []
    
    for emp_id in sorted(employee_rate.keys()):
        if emp_id not in weekly_data:
            continue
        
        weeks = {}
        
        for (week_start, day), minutes in weekly_data[emp_id].items():
            if week_start not in weeks:
                weeks[week_start] = {"paid": [], "day_paid": defaultdict(int)}
            
            weeks[week_start]["paid"].extend(minutes)
            weeks[week_start]["day_paid"][day] += len(minutes)
        
        for week_start in sorted(weeks.keys()):
            week_data = weeks[week_start]
            paid_minutes_list = sorted(week_data["paid"])
            day_paid = week_data["day_paid"]
            
            # Count paid minutes excluding holidays
            total_paid = len(paid_minutes_list)
            non_holiday_paid = sum(
                count for day, count in day_paid.items() if day not in holidays
            )
            
            # Calculate overtime
            overtime_minutes = max(0, non_holiday_paid - weekly_limit)
            
            # Calculate pay
            rate_cents_per_min = Decimal(employee_rate[emp_id]) / Decimal(60)
            total_pay = Decimal(0)
            
            regular_count = 0
            for minute_utc in paid_minutes_list:
                minute_site = minute_utc + utc_offset
                day = minute_site.strftime("%Y-%m-%d")
                
                is_holiday = day in holidays
                is_night = is_night_minute(minute_site)
                
                # Determine if this minute is overtime
                if not is_holiday:
                    if regular_count < weekly_limit:
                        is_overtime = False
                        regular_count += 1
                    else:
                        is_overtime = True
                else:
                    is_overtime = False
                
                # Determine applicable percentage
                applicable_percent = 0
                if is_holiday:
                    applicable_percent = holiday_percent
                if is_night:
                    applicable_percent = max(applicable_percent, night_percent)
                if is_overtime:
                    applicable_percent = max(applicable_percent, overtime_percent)
                
                minute_pay = rate_cents_per_min * (1 + Decimal(applicable_percent) / Decimal(100))
                total_pay += minute_pay
            
            pay_cents = int(total_pay.quantize(Decimal('1'), rounding=ROUND_HALF_UP))
            
            result.append({
                "week": week_start.strftime("%Y-%m-%d"),
                "employee": emp_id,
                "paid_minutes": total_paid,
                "overtime_minutes": overtime_minutes,
                "pay": pay_cents
            })
    
    # Sort by week, then by employee
    result.sort(key=lambda x: (x["week"], sort_employee_key(x["employee"])))
    
    return result

def parse_offset(offset_str):
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return timedelta(hours=sign*hours, minutes=sign*minutes)

def get_week_start(dt):
    # Sunday is weekday 6
    days_since_sunday = (dt.weekday() + 1) % 7
    week_start = dt - timedelta(days=days_since_sunday)
    return week_start.replace(hour=0, minute=0, second=0, microsecond=0)

def is_night_minute(dt):
    hour = dt.hour
    return hour >= 22 or hour < 6

def sort_employee_key(emp_id):
    return (len(emp_id), emp_id)
