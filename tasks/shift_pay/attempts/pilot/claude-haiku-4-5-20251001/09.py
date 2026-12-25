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
    weekly_data = defaultdict(lambda: defaultdict(list))
    
    for shift in shifts:
        emp_id = shift["employee"]
        start_utc = datetime.fromisoformat(shift["start"].replace('Z', '+00:00'))
        end_utc = datetime.fromisoformat(shift["end"].replace('Z', '+00:00'))
        
        # Convert to site time
        start_site = start_utc + timedelta(minutes=utc_offset)
        end_site = end_utc + timedelta(minutes=utc_offset)
        
        # Process shift minute by minute
        current = start_site
        while current < end_site:
            day = current.date()
            week = get_week_start(day)
            
            # Find how many minutes of this shift are in this day
            day_end = datetime.combine(day, datetime.max.time()).replace(hour=23, minute=59, second=59)
            next_day_start = datetime.combine(day + timedelta(days=1), datetime.min.time())
            
            minutes_in_day = int((min(end_site, next_day_start) - current).total_seconds() // 60)
            
            weekly_data[emp_id][(week, day)].append({
                "start": current,
                "minutes": minutes_in_day,
                "end_utc": end_utc,
                "start_utc": start_utc
            })
            
            current += timedelta(minutes=minutes_in_day)
    
    # Calculate pay per week per employee
    result = []
    
    for emp_id in sorted(employee_rates.keys()):
        rate = employee_rates[emp_id]
        emp_weeks = weekly_data[emp_id]
        
        # Group by week
        weeks_map = defaultdict(list)
        for (week, day), day_shifts in emp_weeks.items():
            weeks_map[week].extend(day_shifts)
        
        for week in sorted(weeks_map.keys()):
            day_shifts = weeks_map[week]
            
            # Process shifts in order
            paid_minutes = 0
            overtime_minutes = 0
            total_pay = Decimal(0)
            
            # Calculate total paid minutes for the week (excluding breaks and holidays)
            shift_specs = []
            for shift in day_shifts:
                start = shift["start"]
                end = start + timedelta(minutes=shift["minutes"])
                day = start.date()
                
                shift_duration = shift["minutes"]
                break_len = break_minutes if shift_duration > break_after else 0
                paid_in_shift = shift_duration - break_len
                
                is_holiday = day in holidays
                shift_specs.append({
                    "start": start,
                    "minutes": shift["minutes"],
                    "paid_minutes": paid_in_shift,
                    "break_len": break_len,
                    "is_holiday": is_holiday
                })
            
            # Count paid minutes (non-holiday)
            total_paid_non_holiday = sum(s["paid_minutes"] for s in shift_specs if not s["is_holiday"])
            
            # Process each shift
            regular_minutes_left = max(0, weekly_limit - total_paid_non_holiday) if total_paid_non_holiday > 0 else weekly_limit
            
            for shift_spec in shift_specs:
                start = shift_spec["start"]
                total_minutes = shift_spec["minutes"]
                break_len = shift_spec["break_len"]
                is_holiday = shift_spec["is_holiday"]
                
                # Minute by minute processing
                for i in range(total_minutes):
                    minute_time = start + timedelta(minutes=i)
                    
                    if i >= total_minutes - break_len:
                        continue  # Skip break minutes
                    
                    day = minute_time.date()
                    paid_minutes += 1
                    
                    # Determine applicable percentage
                    hour = minute_time.hour
                    is_night = hour >= 22 or hour < 6
                    
                    if is_holiday:
                        applicable_percent = holiday_percent
                    else:
                        # Check if overtime
                        is_overtime = False
                        if not is_holiday:
                            remaining = max(0, weekly_limit)
                            count = 0
                            for sp in shift_specs:
                                if sp == shift_spec:
                                    break
                                count += sp["paid_minutes"] if not sp["is_holiday"] else 0
                            
                            pos_in_shift = i
                            count += pos_in_shift
                            
                            if count >= weekly_limit:
                                is_overtime = True
                                overtime_minutes += 1
                        
                        applicable_percent = max(
                            night_percent if is_night else 0,
                            overtime_percent if is_overtime else 0
                        )
                    
                    # Calculate pay
                    base_rate = Decimal(rate) / Decimal(60)
                    extra = base_rate * Decimal(applicable_percent) / Decimal(100)
                    minute_pay = base_rate + extra
                    total_pay += minute_pay
            
            paid_minutes = sum(s["paid_minutes"] for s in shift_specs)
            
            # Recalculate overtime properly
            overtime_minutes = 0
            count = 0
            for shift_spec in shift_specs:
                if not shift_spec["is_holiday"]:
                    if count + shift_spec["paid_minutes"] > weekly_limit:
                        overtime_minutes += max(0, count + shift_spec["paid_minutes"] - weekly_limit)
                        count = weekly_limit
                    else:
                        count += shift_spec["paid_minutes"]
            
            # Recalculate pay with correct logic
            total_pay = Decimal(0)
            count = 0
            
            for shift_spec in shift_specs:
                start = shift_spec["start"]
                total_minutes = shift_spec["minutes"]
                break_len = shift_spec["break_len"]
                is_holiday = shift_spec["is_holiday"]
                
                for i in range(total_minutes):
                    if i >= total_minutes - break_len:
                        continue
                    
                    minute_time = start + timedelta(minutes=i)
                    day = minute_time.date()
                    hour = minute_time.hour
                    is_night = hour >= 22 or hour < 6
                    
                    base_rate = Decimal(rate) / Decimal(60)
                    
                    if is_holiday:
                        applicable_percent = holiday_percent
                    else:
                        is_overtime = count >= weekly_limit
                        applicable_percent = max(
                            night_percent if is_night else 0,
                            overtime_percent if is_overtime else 0
                        )
                        count += 1
                    
                    extra = base_rate * Decimal(applicable_percent) / Decimal(100)
                    minute_pay = base_rate + extra
                    total_pay += minute_pay
            
            # Round to nearest cent
            pay_cents = int(total_pay.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
            
            if paid_minutes > 0:
                result.append({
                    "week": week.isoformat(),
                    "employee": emp_id,
                    "paid_minutes": paid_minutes,
                    "overtime_minutes": overtime_minutes,
                    "pay": pay_cents
                })
    
    # Sort result
    result.sort(key=lambda x: (x["week"], sort_key_employee(x["employee"])))
    
    return result

def parse_offset(offset_str):
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return sign * (hours * 60 + minutes)

def get_week_start(date):
    # Sunday is weekday 6, so we need to subtract days to get to Sunday
    days_since_sunday = (date.weekday() + 1) % 7
    return date - timedelta(days=days_since_sunday)

def sort_key_employee(emp_id):
    # digits before letters, shorter before longer
    return (len(emp_id), emp_id)
