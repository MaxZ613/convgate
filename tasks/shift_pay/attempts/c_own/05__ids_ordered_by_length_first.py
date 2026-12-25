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
    
    # Collect all minutes worked per employee per week
    week_minutes = defaultdict(lambda: defaultdict(list))
    
    for shift in sorted(shifts, key=lambda s: s["start"]):
        emp_id = shift["employee"]
        rate = employees[emp_id]
        
        start_utc = datetime.fromisoformat(shift["start"].replace('Z', '+00:00'))
        end_utc = datetime.fromisoformat(shift["end"].replace('Z', '+00:00'))
        
        start_site = start_utc + utc_offset
        end_site = end_utc + utc_offset
        
        total_minutes = int((end_utc - start_utc).total_seconds() / 60)
        break_mins = rules["break_minutes"] if total_minutes > rules["break_after"] else 0
        end_break = end_site - timedelta(minutes=break_mins)
        
        for minute_offset in range(total_minutes):
            minute_time = start_site + timedelta(minutes=minute_offset)
            
            if minute_time >= end_break:
                continue
            
            ws = minute_time - timedelta(days=(minute_time.weekday() + 1) % 7)
            ws = ws.replace(hour=0, minute=0, second=0, microsecond=0)
            ws_key = ws.strftime("%Y-%m-%d")
            
            is_holiday = minute_time.strftime("%Y-%m-%d") in holidays
            hour = minute_time.hour
            is_night = hour >= 22 or hour < 6
            
            week_minutes[ws_key][emp_id].append({
                "time": minute_time,
                "is_holiday": is_holiday,
                "is_night": is_night
            })
    
    result = []
    
    for week_key in sorted(week_minutes.keys()):
        for emp_id in sorted(week_minutes[week_key].keys(), key=lambda x: (len(x), x)):
            rate = employees[emp_id]
            minutes = week_minutes[week_key][emp_id]
            
            paid_minutes_total = 0
            overtime_minutes_total = 0
            holiday_minutes = 0
            pay_total = Decimal(0)
            
            for minute_data in minutes:
                is_holiday = minute_data["is_holiday"]
                is_night = minute_data["is_night"]
                
                holiday_minutes += is_holiday
                if not is_holiday:
                    if paid_minutes_total - holiday_minutes < rules["weekly_limit"]:
                        is_overtime = False
                        paid_minutes_total += 1
                    else:
                        is_overtime = True
                        overtime_minutes_total += 1
                else:
                    is_overtime = False
                    paid_minutes_total += 1
                
                # Calculate extra percentage
                night_extra = rules["night_percent"] if is_night else 0
                holiday_extra = rules["holiday_percent"] if is_holiday else 0
                overtime_extra = rules["overtime_percent"] if is_overtime else 0
                
                extra = max(night_extra, holiday_extra, overtime_extra)
                base_rate = Decimal(rate)
                minute_pay = base_rate * (1 + Decimal(extra) / Decimal(100))
                pay_total += minute_pay
            
            pay_cents = int((pay_total / 60).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
            result.append({
                "week": week_key,
                "employee": emp_id,
                "paid_minutes": paid_minutes_total + overtime_minutes_total,
                "overtime_minutes": overtime_minutes_total,
                "pay": pay_cents
            })
    
    return result
