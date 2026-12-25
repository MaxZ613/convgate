import json
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

def solve(data: dict) -> list[dict]:
    site_offset = parse_offset(data["site"]["utc_offset"])
    holidays = set(data["site"]["holidays"])
    rules = data["rules"]
    employees = {emp["id"]: emp["rate"] for emp in data["employees"]}
    shifts = data["shifts"]
    
    # Group shifts by employee and week
    weekly_data = {}  # (employee, week_start_date) -> list of paid minute groups
    
    for shift in sorted(shifts, key=lambda s: s["start"]):
        emp_id = shift["employee"]
        start_utc = datetime.fromisoformat(shift["start"].replace('Z', '+00:00'))
        end_utc = datetime.fromisoformat(shift["end"].replace('Z', '+00:00'))
        
        # Convert to site time
        start_site = start_utc + timedelta(hours=site_offset[0], minutes=site_offset[1])
        end_site = end_utc + timedelta(hours=site_offset[0], minutes=site_offset[1])
        
        # Calculate break
        total_minutes = int((end_utc - start_utc).total_seconds() / 60)
        break_minutes = 0
        if total_minutes > rules["break_after"]:
            break_minutes = rules["break_minutes"]
        
        paid_minutes = total_minutes - break_minutes
        
        # Process each minute of paid work
        current = start_site
        break_start = end_site - timedelta(minutes=break_minutes)
        
        while current < end_site:
            if current >= break_start:
                # In break, skip
                current += timedelta(minutes=1)
                continue
            
            day_date = current.date()
            week_start = get_week_start(day_date)
            week_key = (emp_id, str(week_start))
            
            if week_key not in weekly_data:
                weekly_data[week_key] = []
            
            is_holiday = str(day_date) in holidays
            is_night = 22 <= current.hour or current.hour < 6
            
            weekly_data[week_key].append({
                "minute": current,
                "is_holiday": is_holiday,
                "is_night": is_night,
                "rate_cents": employees[emp_id] * 60
            })
            
            current += timedelta(minutes=1)
    
    # Calculate pay for each employee and week
    result = []
    
    for (emp_id, week_str), minute_list in sorted(weekly_data.items()):
        week_date = datetime.fromisoformat(week_str).date()
        
        # Separate holiday and non-holiday minutes
        holiday_minutes = [m for m in minute_list if m["is_holiday"]]
        regular_minutes = [m for m in minute_list if not m["is_holiday"]]
        
        # Apply weekly limit to regular minutes
        regular_paid = min(len(regular_minutes), rules["weekly_limit"])
        overtime_paid = max(0, len(regular_minutes) - rules["weekly_limit"])
        
        total_pay = Decimal(0)
        
        # Calculate pay for regular minutes
        for i, minute in enumerate(regular_minutes[:regular_paid]):
            base = Decimal(minute["rate_cents"]) / Decimal(60)
            extra_percent = Decimal(0)
            
            if minute["is_night"]:
                extra_percent = max(extra_percent, Decimal(rules["night_percent"]))
            
            pay = base * (Decimal(1) + extra_percent / Decimal(100))
            total_pay += pay
        
        # Calculate pay for overtime minutes
        for minute in regular_minutes[regular_paid:]:
            base = Decimal(minute["rate_cents"]) / Decimal(60)
            extra_percent = Decimal(rules["overtime_percent"])
            
            if minute["is_night"]:
                extra_percent = max(extra_percent, Decimal(rules["night_percent"]))
            
            pay = base * (Decimal(1) + extra_percent / Decimal(100))
            total_pay += pay
        
        # Calculate pay for holiday minutes
        for minute in holiday_minutes:
            base = Decimal(minute["rate_cents"]) / Decimal(60)
            extra_percent = Decimal(rules["holiday_percent"])
            
            if minute["is_night"]:
                extra_percent = max(extra_percent, Decimal(rules["night_percent"]))
            
            pay = base * (Decimal(1) + extra_percent / Decimal(100))
            total_pay += pay
        
        # Round to cents
        pay_cents = int((total_pay / 60).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        
        result.append({
            "week": week_str,
            "employee": emp_id,
            "paid_minutes": len(minute_list),
            "overtime_minutes": overtime_paid,
            "pay": pay_cents
        })
    
    # Sort by week, then by employee
    result.sort(key=lambda x: (x["week"], sort_employee_key(x["employee"])))
    
    return result


def parse_offset(offset_str: str) -> tuple[int, int]:
    sign = 1 if offset_str[0] == '+' else -1
    parts = offset_str[1:].split(':')
    hours = int(parts[0]) * sign
    minutes = int(parts[1]) * sign
    return (hours, minutes)


def get_week_start(date):
    # Sunday is weekday 6 in Python's weekday()
    days_since_sunday = (date.weekday() + 1) % 7
    return date - timedelta(days=days_since_sunday)


def sort_employee_key(emp_id: str):
    # Digits before letters, shorter before longer
    return (len(emp_id), emp_id)
