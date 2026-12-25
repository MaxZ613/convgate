import json
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from collections import defaultdict

def solve(data):
    site = data["site"]
    rules = data["rules"]
    employees = {e["id"]: e["rate"] for e in data["employees"]}
    shifts = data["shifts"]
    
    utc_offset = parse_offset(site["utc_offset"])
    holidays = set(site["holidays"])
    
    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_percent = rules["night_percent"]
    overtime_percent = rules["overtime_percent"]
    holiday_percent = rules["holiday_percent"]
    
    # Group shifts by employee and week
    weekly_data = defaultdict(lambda: defaultdict(list))
    
    for shift in shifts:
        emp_id = shift["employee"]
        start_utc = datetime.fromisoformat(shift["start"].replace('Z', '+00:00'))
        end_utc = datetime.fromisoformat(shift["end"].replace('Z', '+00:00'))
        
        # Convert to site time
        start_site = start_utc + utc_offset
        end_site = end_utc + utc_offset
        
        # Calculate paid minutes and break
        total_minutes = int((end_utc - start_utc).total_seconds() / 60)
        if total_minutes > break_after:
            paid_minutes = total_minutes - break_minutes
            break_start_utc = end_utc - timedelta(minutes=break_minutes)
        else:
            paid_minutes = total_minutes
            break_start_utc = end_utc
        
        # Iterate through each paid minute
        current_utc = start_utc
        while current_utc < end_utc:
            if current_utc >= break_start_utc:
                current_utc += timedelta(minutes=1)
                continue
            
            current_site = current_utc + utc_offset
            week_start = get_week_start(current_site)
            day_str = current_site.strftime("%Y-%m-%d")
            
            is_night = is_night_time(current_site)
            is_holiday = day_str in holidays
            
            weekly_data[emp_id][(week_start, day_str)].append({
                'utc_time': current_utc,
                'is_night': is_night,
                'is_holiday': is_holiday
            })
            
            current_utc += timedelta(minutes=1)
    
    # Calculate pay for each employee and week
    result = []
    
    for emp_id in sorted(employees.keys()):
        rate_per_minute = Decimal(employees[emp_id]) / Decimal(60)
        
        week_dict = defaultdict(lambda: {'minutes': [], 'paid_total': 0})
        
        for (week_start, day_str), minutes_data in weekly_data[emp_id].items():
            for minute_data in minutes_data:
                week_dict[week_start]['minutes'].append(minute_data)
        
        for week_start in sorted(week_dict.keys()):
            minutes_list = week_dict[week_start]['minutes']
            minutes_list.sort(key=lambda x: x['utc_time'])
            
            paid_minutes = len(minutes_list)
            
            # Count non-holiday minutes for overtime calculation
            non_holiday_minutes = [m for m in minutes_list if not m['is_holiday']]
            overtime_minutes = max(0, len(non_holiday_minutes) - weekly_limit)
            
            pay = Decimal(0)
            non_holiday_count = 0
            
            for minute_data in minutes_list:
                is_overtime = False
                if not minute_data['is_holiday']:
                    if non_holiday_count >= weekly_limit:
                        is_overtime = True
                    non_holiday_count += 1
                
                # Determine which extra applies
                extra_percent = 0
                if minute_data['is_holiday']:
                    extra_percent = holiday_percent
                elif is_overtime:
                    extra_percent = overtime_percent
                
                if minute_data['is_night']:
                    extra_percent = max(extra_percent, night_percent)
                
                minute_pay = rate_per_minute * (1 + Decimal(extra_percent) / Decimal(100))
                pay += minute_pay
            
            pay_cents = int(pay.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
            
            result.append({
                "week": week_start.strftime("%Y-%m-%d"),
                "employee": emp_id,
                "paid_minutes": paid_minutes,
                "overtime_minutes": overtime_minutes,
                "pay": pay_cents
            })
    
    # Sort by week, then by employee
    result.sort(key=lambda x: (x["week"], sort_key(x["employee"])))
    
    return result

def parse_offset(offset_str):
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return timedelta(hours=sign * hours, minutes=sign * minutes)

def get_week_start(site_time):
    # Week starts on Sunday
    days_since_sunday = site_time.weekday() + 1  # Monday is 0, so +1 makes Sunday 0
    if days_since_sunday == 7:
        days_since_sunday = 0
    week_start = site_time - timedelta(days=days_since_sunday)
    return week_start.replace(hour=0, minute=0, second=0, microsecond=0)

def is_night_time(site_time):
    hour = site_time.hour
    return hour >= 22 or hour < 6

def sort_key(emp_id):
    # Digits before letters, shorter before longer with same prefix
    return tuple(
        (0, int(c)) if c.isdigit() else (1, c)
        for c in emp_id
    )
