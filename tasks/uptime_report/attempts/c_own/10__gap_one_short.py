import json
from datetime import datetime, timedelta
from calendar import monthrange

def solve(data):
    first_month_str = data["first_month"]
    months_count = data["months"]
    reports = data["reports"]
    quorum = data["quorum"]
    join_gap = data["join_gap"]
    min_length = data["min_length"]
    maintenance = data["maintenance"]
    notice = data["notice"]
    allowance = data["allowance"]
    
    # Parse first month
    first_year, first_month_num = map(int, first_month_str.split("-"))
    
    # Generate all months in the report
    report_months = []
    year, month = first_year, first_month_num
    for _ in range(months_count):
        report_months.append((year, month))
        month += 1
        if month > 12:
            month = 1
            year += 1
    
    # Helper to convert TIME string to minutes since epoch
    def time_to_minutes(time_str):
        dt = datetime.strptime(time_str, "%Y-%m-%d %H:%M")
        epoch = datetime(2000, 1, 1)
        return int((dt - epoch).total_seconds() // 60)
    
    # Helper to get month range in minutes
    def month_range(year, month):
        first_day = datetime(year, month, 1)
        last_day_num = monthrange(year, month)[1]
        last_day = datetime(year, month, last_day_num)
        end_of_month = datetime(year, month, last_day_num, 23, 59)
        
        start_min = int((first_day - datetime(2000, 1, 1)).total_seconds() // 60)
        end_min = int((end_of_month - datetime(2000, 1, 1)).total_seconds() // 60)
        return start_min, end_min
    
    # Build incidents from reports
    # For each minute, count how many probes report it as bad
    minute_reports = {}
    
    for report in reports:
        start = time_to_minutes(report["start"])
        end = time_to_minutes(report["end"])
        probe = report["probe"]
        
        for minute in range(start, end + 1):
            if minute not in minute_reports:
                minute_reports[minute] = set()
            minute_reports[minute].add(probe)
    
    # Find bad minutes (quorum or more probes report it)
    bad_minutes = sorted([m for m, probes in minute_reports.items() if len(probes) >= quorum])
    
    # Group into stretches and incidents
    incidents = []
    if bad_minutes:
        current_stretch_start = bad_minutes[0]
        current_stretch_end = bad_minutes[0]
        
        for i in range(1, len(bad_minutes)):
            if bad_minutes[i] - current_stretch_end <= join_gap:
                current_stretch_end = bad_minutes[i]
            else:
                # End current incident
                incident_start = current_stretch_start
                incident_end = current_stretch_end
                
                if incident_end - incident_start + 1 >= min_length:
                    incidents.append((incident_start, incident_end))
                
                current_stretch_start = bad_minutes[i]
                current_stretch_end = bad_minutes[i]
        
        # Don't forget the last incident
        if current_stretch_end - current_stretch_start + 1 >= min_length:
            incidents.append((current_stretch_start, current_stretch_end))
    
    # Process maintenance windows
    valid_windows = []
    for window in maintenance:
        announced = time_to_minutes(window["announced"])
        start = time_to_minutes(window["start"])
        
        if start - announced >= notice * 60:
            end = time_to_minutes(window["end"])
            valid_windows.append((start, end))
    
    # Build result for each month
    result_months = []
    
    for year, month in report_months:
        month_start, month_end = month_range(year, month)
        
        # Excused minutes in this month from valid windows
        excused_minutes = set()
        for win_start, win_end in valid_windows:
            for minute in range(max(win_start, month_start), min(win_end, month_end + 1)):
                excused_minutes.add(minute)
        
        # Sort and keep only first `allowance` minutes
        excused_sorted = sorted(excused_minutes)[:allowance]
        excused_set = set(excused_sorted)
        
        # Service time is all minutes in month except excused
        service_time = month_end - month_start + 1 - len(excused_set)
        
        # Down time is incidents that overlap with service time
        down_time = 0
        for inc_start, inc_end in incidents:
            overlap_start = max(inc_start, month_start)
            overlap_end = min(inc_end, month_end)
            
            if overlap_start <= overlap_end:
                for minute in range(overlap_start, overlap_end + 1):
                    if minute not in excused_set:
                        down_time += 1
        
        # Count incidents whose first minute is in this month
        incident_count = sum(1 for inc_start, _ in incidents 
                           if month_start <= inc_start <= month_end)
        
        # Calculate availability
        if service_time > 0:
            availability = ((service_time - down_time) * 100000) // service_time
        else:
            availability = None
        
        result_months.append({
            "month": f"{year:04d}-{month:02d}",
            "incidents": incident_count,
            "excused": len(excused_set),
            "down": down_time,
            "availability": availability
        })
    
    # Calculate overall availability
    total_service_time = sum(m["down"] for m in result_months)
    total_service_time = sum(
        (month_range(y, m)[1] - month_range(y, m)[0] + 1)
        for y, m in report_months
    ) - sum(m["excused"] for m in result_months)
    
    total_down_time = sum(m["down"] for m in result_months)
    
    if total_service_time > 0:
        overall_availability = (total_service_time - total_down_time) * 100000 // total_service_time
    else:
        overall_availability = None
    
    return {
        "months": result_months,
        "overall": overall_availability
    }
