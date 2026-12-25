import json
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from collections import defaultdict

def solve(data):
    site = data["site"]
    rules = data["rules"]
    employees_list = data["employees"]
    shifts_list = data["shifts"]
    
    utc_offset = parse_offset(site["utc_offset"])
    holidays = set(site["holidays"])
    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_percent = rules["night_percent"]
    overtime_percent = rules["overtime_percent"]
    holiday_percent = rules["holiday_percent"]
    
    # Build employee map
    employees = {emp["id"]: emp["rate"] for emp in employees_list}
    
    # Group shifts by employee and week
    weekly_shifts = defaultdict(lambda: defaultdict(list))
    
    for shift in sorted(shifts_list, key=lambda s: s["start"]):
        emp_id = shift["employee"]
        start_utc = datetime.fromisoformat(shift["start"].replace('Z', '+00:00'))
        end_utc = datetime.fromisoformat(shift["end"].replace('Z', '+00:00'))
        
        # Convert to site time
        start_site = start_utc + utc_offset
        end_site = end_utc + utc_offset
        
        # Distribute minutes across days/weeks
        current = start_site
        while current < end_site:
            day_end = datetime(current.year, current.month, current.day, 0, 0, tzinfo=current.tzinfo) + timedelta(days=1)
            period_end = min(end_site, day_end)
            
            # Minutes in this day
            minutes = int((period_end - current).total_seconds() / 60)
            
            # Week starts on Sunday
            week_start = current - timedelta(days=(current.weekday() + 1) % 7)
            week_start = datetime(week_start.year, week_start.month, week_start.day)
            week_key = week_start.strftime("%Y-%m-%d")
            day_key = current.strftime("%Y-%m-%d")
            
            weekly_shifts[emp_id][(week_key, day_key)].append({
                "start": current,
                "end": period_end,
                "minutes": minutes,
                "break": max(0, int((period_end - max(current, end_site - timedelta(minutes=break_minutes))).total_seconds() / 60)) if end_site - start_site > timedelta(minutes=break_after) else 0
            })
            
            current = period_end
    
    # Calculate pay for each employee and week
    result = []
    
    for emp_id in sorted(employees.keys(), key=lambda x: (len(x), x)):
        for week_key in sorted({w for w, _ in weekly_shifts[emp_id]}):
            week_start = datetime.fromisoformat(week_key)
            
            # Collect all paid minutes for the week
            week_paid = []
            for (w_key, d_key), day_shifts in sorted(weekly_shifts[emp_id].items()):
                if w_key != week_key:
                    continue
                
                is_holiday = d_key in holidays
                
                for shift in day_shifts:
                    # Calculate break
                    total_shift_minutes = int((shift["end"] - shift["start"]).total_seconds() / 60)
                    has_break = total_shift_minutes > break_after
                    break_count = shift["break"]
                    
                    # Distribute minutes
                    current = shift["start"]
                    minutes_left = total_shift_minutes - break_count
                    break_left = break_count
                    
                    while minutes_left > 0 or break_left > 0:
                        if minutes_left <= 0:
                            # This minute is break
                            break_left -= 1
                            current += timedelta(minutes=1)
                        else:
                            # This minute is paid
                            is_night = current.hour >= 22 or current.hour < 6
                            is_ot = False  # Will be determined later
                            
                            week_paid.append({
                                "minute": current,
                                "is_holiday": is_holiday,
                                "is_night": is_night,
                                "minute_index": len(week_paid)
                            })
                            minutes_left -= 1
                            current += timedelta(minutes=1)
            
            if not week_paid:
                continue
            
            # Determine overtime
            paid_minutes_count = 0
            rate = Decimal(employees[emp_id])
            total_pay = Decimal(0)
            overtime_count = 0
            
            for item in week_paid:
                is_holiday = item["is_holiday"]
                is_night = item["is_night"]
                
                if not is_holiday:
                    paid_minutes_count += 1
                    is_ot = paid_minutes_count > weekly_limit
                else:
                    is_ot = False
                
                if is_ot:
                    overtime_count += 1
                
                # Calculate extra percent
                extra = 0
                if is_night:
                    extra = max(extra, night_percent)
                if is_ot:
                    extra = max(extra, overtime_percent)
                if is_holiday:
                    extra = max(extra, holiday_percent)
                
                # Calculate pay for this minute
                minute_pay = rate * (1 + Decimal(extra) / 100)
                total_pay += minute_pay
            
            # Round to cents
            total_pay_cents = int((total_pay / 60).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
            
            result.append({
                "week": week_key,
                "employee": emp_id,
                "paid_minutes": len(week_paid),
                "overtime_minutes": overtime_count,
                "pay": total_pay_cents
            })
    
    result.sort(key=lambda r: r["week"])
    return result

def parse_offset(offset_str):
    sign = 1 if offset_str[0] == '+' else -1
    parts = offset_str[1:].split(':')
    hours = int(parts[0])
    minutes = int(parts[1])
    return timedelta(hours=sign*hours, minutes=sign*minutes)
