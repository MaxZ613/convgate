import json
from datetime import datetime, timedelta
from calendar import monthrange

def solve(data):
    first_month = data["first_month"]
    months_count = data["months"]
    reports = data["reports"]
    quorum = data["quorum"]
    join_gap = data["join_gap"]
    min_length = data["min_length"]
    maintenance = data["maintenance"]
    notice = data["notice"]
    allowance = data["allowance"]
    
    # Parse first month
    year, month = map(int, first_month.split("-"))
    
    # Generate all months in report period
    report_months = []
    current_year, current_month = year, month
    for _ in range(months_count):
        report_months.append((current_year, current_month))
        current_month += 1
        if current_month > 12:
            current_month = 1
            current_year += 1
    
    # Convert time string to datetime
    def parse_time(time_str):
        return datetime.strptime(time_str, "%Y-%m-%d %H:%M")
    
    # Get month start and end times (inclusive/exclusive)
    def get_month_bounds(year, month):
        start = datetime(year, month, 1, 0, 0)
        _, days_in_month = monthrange(year, month)
        end = datetime(year, month, days_in_month, 23, 59) + timedelta(minutes=1)
        return start, end
    
    # Convert datetime to minute index (0-based from some epoch)
    def datetime_to_minutes(dt):
        epoch = datetime(2000, 1, 1, 0, 0)
        return int((dt - epoch).total_seconds() // 60)
    
    # Find all bad minutes (covered by at least quorum probes)
    all_bad_minutes = set()
    
    for report in reports:
        start_time = parse_time(report["start"])
        end_time = parse_time(report["end"])
        
        start_min = datetime_to_minutes(start_time)
        end_min = datetime_to_minutes(end_time)
        
        # Count probes per minute
        for minute in range(start_min, end_min + 1):
            if minute not in all_bad_minutes:
                all_bad_minutes.add((minute, report["probe"]))
    
    # Count bad minutes by minute index
    bad_minute_count = {}
    for minute, probe in all_bad_minutes:
        bad_minute_count[minute] = bad_minute_count.get(minute, 0) + 1
    
    # Find stretches of bad minutes (at least quorum probes down)
    bad_minutes_set = {m for m, count in bad_minute_count.items() if count >= quorum}
    bad_minutes_sorted = sorted(bad_minutes_set)
    
    # Join stretches with join_gap
    incidents = []
    if bad_minutes_sorted:
        current_start = bad_minutes_sorted[0]
        current_end = bad_minutes_sorted[0]
        
        for minute in bad_minutes_sorted[1:]:
            if minute - current_end <= join_gap + 1:
                current_end = minute
            else:
                # End current incident
                if current_end - current_start + 1 >= min_length:
                    incidents.append((current_start, current_end))
                current_start = minute
                current_end = minute
        
        # Don't forget last incident
        if current_end - current_start + 1 >= min_length:
            incidents.append((current_start, current_end))
    
    # Find valid maintenance windows
    valid_windows = []
    for window in maintenance:
        start_time = parse_time(window["start"])
        announced_time = parse_time(window["announced"])
        
        if (start_time - announced_time).total_seconds() / 3600 >= notice:
            end_time = parse_time(window["end"])
            start_min = datetime_to_minutes(start_time)
            end_min = datetime_to_minutes(end_time)
            valid_windows.append((start_min, end_min - 1))  # end is exclusive
    
    # Process each month
    result_months = []
    overall_service_time = 0
    overall_down_time = 0
    
    for year, month in report_months:
        month_start, month_end = get_month_bounds(year, month)
        month_start_min = datetime_to_minutes(month_start)
        month_end_min = datetime_to_minutes(month_end)
        
        # Total minutes in month
        days_in_month = monthrange(year, month)[1]
        total_minutes = days_in_month * 1440
        
        # Find excused minutes in this month
        excused_minutes = set()
        for win_start, win_end in valid_windows:
            for minute in range(max(win_start, month_start_min), min(win_end + 1, month_end_min)):
                excused_minutes.add(minute)
        
        # Limit excused to allowance
        excused_list = sorted(excused_minutes)
        excused_count = min(len(excused_list), allowance)
        excused_set = set(excused_list[:excused_count])
        
        # Service time = total - excused
        service_time = total_minutes - excused_count
        
        # Find incidents in this month
        month_incidents = []
        for inc_start, inc_end in incidents:
            if month_start_min <= inc_start < month_end_min:
                month_incidents.append((inc_start, inc_end))
        
        # Calculate down time (incident minutes in service time)
        down_time = 0
        for inc_start, inc_end in month_incidents:
            for minute in range(inc_start, inc_end + 1):
                if month_start_min <= minute < month_end_min and minute not in excused_set:
                    down_time += 1
        
        # Calculate availability
        if service_time > 0:
            availability = ((service_time - down_time) * 100000) // service_time
        else:
            availability = None
        
        result_months.append({
            "month": f"{year:04d}-{month:02d}",
            "incidents": len(month_incidents),
            "excused": excused_count,
            "down": down_time,
            "availability": availability
        })
        
        overall_service_time += service_time
        overall_down_time += down_time
    
    # Overall availability
    if overall_service_time > 0:
        overall_availability = ((overall_service_time - overall_down_time) * 100000) // overall_service_time
    else:
        overall_availability = None
    
    return {
        "months": result_months,
        "overall": overall_availability
    }
