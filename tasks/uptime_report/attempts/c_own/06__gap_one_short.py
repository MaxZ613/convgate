import json
from datetime import datetime, timedelta

class relativedelta:
    def __init__(self, months):
        self.months = months

    def __radd__(self, date):
        month = date.month - 1 + self.months
        return date.replace(year=date.year + month // 12, month=month % 12 + 1)

def solve(data):
    first_month = data["first_month"]
    months = data["months"]
    reports = data["reports"]
    quorum = data["quorum"]
    join_gap = data["join_gap"]
    min_length = data["min_length"]
    maintenance = data["maintenance"]
    notice = data["notice"]
    allowance = data["allowance"]
    
    # Parse first month
    first_month_dt = datetime.strptime(first_month, "%Y-%m")
    last_month_dt = first_month_dt + relativedelta(months=months-1)
    
    # Helper to convert TIME string to datetime
    def parse_time(time_str):
        return datetime.strptime(time_str, "%Y-%m-%d %H:%M")
    
    # Helper to get month range (inclusive start, exclusive end)
    def month_range(month_dt):
        start = month_dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        end = start + relativedelta(months=1)
        return start, end
    
    # Helper to convert datetime to minute offset from epoch
    def to_minutes(dt):
        epoch = datetime(2000, 1, 1)
        return int((dt - epoch).total_seconds() // 60)
    
    # Helper to convert minute offset back to datetime
    def from_minutes(mins):
        epoch = datetime(2000, 1, 1)
        return epoch + timedelta(minutes=mins)
    
    # Find all bad minutes (where >= quorum probes report)
    bad_minutes = {}  # minute -> count of probes
    
    for report in reports:
        start_time = parse_time(report["start"])
        end_time = parse_time(report["end"])
        start_min = to_minutes(start_time)
        end_min = to_minutes(end_time)
        
        for minute in range(start_min, end_min + 1):
            if minute not in bad_minutes:
                bad_minutes[minute] = set()
            bad_minutes[minute].add(report["probe"])
    
    # Filter to only minutes where >= quorum probes report
    bad_minutes_set = {m for m, probes in bad_minutes.items() if len(probes) >= quorum}
    
    # Find stretches of bad minutes
    stretches = []
    if bad_minutes_set:
        sorted_bad = sorted(bad_minutes_set)
        current_stretch = [sorted_bad[0], sorted_bad[0]]
        
        for minute in sorted_bad[1:]:
            if minute - current_stretch[1] <= join_gap:
                current_stretch[1] = minute
            else:
                stretches.append(current_stretch)
                current_stretch = [minute, minute]
        stretches.append(current_stretch)
    
    # Merge stretches into incidents
    incidents = []
    for start_min, end_min in stretches:
        length = end_min - start_min + 1
        if length >= min_length:
            incidents.append((start_min, end_min))
    
    # Process maintenance windows
    valid_maintenance = []
    for window in maintenance:
        start_time = parse_time(window["start"])
        end_time = parse_time(window["end"])
        announced_time = parse_time(window["announced"])
        
        # Check if announced in time
        if (start_time - announced_time).total_seconds() / 3600 >= notice:
            start_min = to_minutes(start_time)
            end_min = to_minutes(end_time)
            valid_maintenance.append((start_min, end_min - 1))  # end is exclusive in windows
    
    # Build result for each month
    result_months = []
    
    for month_offset in range(months):
        current_month_dt = first_month_dt + relativedelta(months=month_offset)
        month_start, month_end = month_range(current_month_dt)
        month_start_min = to_minutes(month_start)
        month_end_min = to_minutes(month_end) - 1  # Last minute of month
        
        # Count incidents whose first minute lies in this month
        incident_count = sum(1 for s, e in incidents if month_start_min <= s <= month_end_min)
        
        # Find excused minutes in this month
        excused_minutes = set()
        for start_min, end_min in valid_maintenance:
            for minute in range(max(start_min, month_start_min), min(end_min, month_end_min) + 1):
                excused_minutes.add(minute)
        
        # Sort excused minutes and keep only first `allowance`
        excused_sorted = sorted(excused_minutes)[:allowance]
        excused_set = set(excused_sorted)
        excused_count = len(excused_set)
        
        # Calculate down time
        down_time = 0
        for inc_start, inc_end in incidents:
            for minute in range(max(inc_start, month_start_min), min(inc_end, month_end_min) + 1):
                if minute not in excused_set:
                    down_time += 1
        
        # Calculate service time
        total_minutes = month_end_min - month_start_min + 1
        service_time = total_minutes - excused_count
        
        # Calculate availability
        if service_time > 0:
            availability = ((service_time - down_time) * 100000) // service_time
        else:
            availability = None
        
        result_months.append({
            "month": current_month_dt.strftime("%Y-%m"),
            "incidents": incident_count,
            "excused": excused_count,
            "down": down_time,
            "availability": availability
        })
    
    # Calculate overall availability
    total_service_time = 0
    total_down_time = 0
    
    for month_offset in range(months):
        current_month_dt = first_month_dt + relativedelta(months=month_offset)
        month_start, month_end = month_range(current_month_dt)
        month_start_min = to_minutes(month_start)
        month_end_min = to_minutes(month_end) - 1
        
        excused_minutes = set()
        for start_min, end_min in valid_maintenance:
            for minute in range(max(start_min, month_start_min), min(end_min, month_end_min) + 1):
                excused_minutes.add(minute)
        
        excused_sorted = sorted(excused_minutes)[:allowance]
        excused_set = set(excused_sorted)
        
        total_minutes = month_end_min - month_start_min + 1
        service_time = total_minutes - len(excused_set)
        total_service_time += service_time
        
        for inc_start, inc_end in incidents:
            for minute in range(max(inc_start, month_start_min), min(inc_end, month_end_min) + 1):
                if minute not in excused_set:
                    total_down_time += 1
    
    if total_service_time > 0:
        overall = ((total_service_time - total_down_time) * 100000) // total_service_time
    else:
        overall = None
    
    return {
        "months": result_months,
        "overall": overall
    }
