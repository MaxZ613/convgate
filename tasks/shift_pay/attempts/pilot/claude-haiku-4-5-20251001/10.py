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
    utc_offset = timedelta(hours=sign*hours, minutes=sign*minutes)
    
    # Parse holidays
    holidays = set(site["holidays"])
    
    # Process shifts
    week_data = defaultdict(lambda: defaultdict(lambda: {"paid_minutes": 0, "overtime_minutes": 0, "pay": Decimal(0)}))
    employee_shifts = defaultdict(list)
    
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
        
        # Store shift info for later processing
        employee_shifts[emp_id].append({
            "start_utc": start_utc,
            "end_utc": end_utc,
            "start_site": start_site,
            "end_site": end_site,
            "total_minutes": total_minutes,
            "break_minutes": break_minutes,
            "paid_minutes": paid_minutes
        })
    
    # Process each employee's shifts
    for emp_id, rate in employees.items():
        shifts_list = employee_shifts[emp_id]
        shifts_list.sort(key=lambda x: x["start_utc"])
        
        # Group by week
        week_shifts = defaultdict(list)
        for shift in shifts_list:
            start_site = shift["start_site"]
            # Find Sunday of this week (site time)
            days_since_sunday = start_site.weekday() + 1  # Monday=0, so Sunday=6
            if days_since_sunday == 7:
                days_since_sunday = 0
            sunday = start_site - timedelta(days=days_since_sunday)
            week_key = sunday.strftime("%Y-%m-%d")
            week_shifts[week_key].append(shift)
        
        # Calculate pay for each week
        weekly_paid_minutes = defaultdict(int)  # For tracking overtime limit
        
        for week_key in sorted(week_shifts.keys()):
            week_start = datetime.fromisoformat(week_key)
            week_end = week_start + timedelta(days=7)
            week_shifts_list = week_shifts[week_key]
            
            total_paid = 0
            total_overtime = 0
            pay = Decimal(0)
            
            for shift in week_shifts_list:
                start_site = shift["start_site"]
                end_site = shift["end_site"]
                total_min = shift["total_minutes"]
                break_min = shift["break_minutes"]
                paid_min = shift["paid_minutes"]
                
                # Distribute paid minutes across minutes worked
                current = start_site
                minutes_processed = 0
                break_start_time = total_min - break_min
                
                while minutes_processed < total_min:
                    if minutes_processed >= break_start_time:
                        # In break period, skip
                        minutes_processed += 1
                        current += timedelta(minutes=1)
                        continue
                    
                    minute_start = current
                    minute_end = current + timedelta(minutes=1)
                    
                    # Check if on holiday
                    is_holiday = minute_start.strftime("%Y-%m-%d") in holidays
                    
                    # Calculate this minute's pay
                    minute_pay = Decimal(rate) / Decimal(60)
                    
                    # Determine applicable percentage
                    extra_percent = 0
                    
                    # Holiday percent
                    if is_holiday:
                        extra_percent = max(extra_percent, rules["holiday_percent"])
                    
                    # Night percent (22:00 to 06:00)
                    hour = minute_start.hour
                    if hour >= 22 or hour < 6:
                        extra_percent = max(extra_percent, rules["night_percent"])
                    
                    # Overtime percent
                    if not is_holiday:
                        weekly_paid_minutes[week_key] += 1
                        if weekly_paid_minutes[week_key] > rules["weekly_limit"]:
                            extra_percent = max(extra_percent, rules["overtime_percent"])
                            total_overtime += 1
                    
                    minute_pay *= (1 + Decimal(extra_percent) / Decimal(100))
                    pay += minute_pay
                    total_paid += 1
                    
                    minutes_processed += 1
                    current += timedelta(minutes=1)
            
            if total_paid > 0:
                pay_cents = int(pay.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
                week_data[week_key][emp_id] = {
                    "paid_minutes": total_paid,
                    "overtime_minutes": total_overtime,
                    "pay": pay_cents
                }
    
    # Format output
    result = []
    for week in sorted(week_data.keys()):
        for emp_id in sorted(week_data[week].keys(), key=lambda x: (len(x), x)):
            entry = week_data[week][emp_id]
            result.append({
                "week": week,
                "employee": emp_id,
                "paid_minutes": entry["paid_minutes"],
                "overtime_minutes": entry["overtime_minutes"],
                "pay": entry["pay"]
            })
    
    return result
