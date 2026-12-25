import json
from datetime import datetime, timedelta
from collections import defaultdict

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
    first_year, first_month_num = map(int, first_month.split("-"))
    
    # Generate all months in the report period
    report_months = []
    current_month = first_month_num
    current_year = first_year
    for _ in range(months):
        report_months.append((current_year, current_month))
        current_month += 1
        if current_month > 12:
            current_month = 1
            current_year += 1
    
    # Parse times to minutes since epoch
    def time_to_minutes(time_str):
        dt = datetime.strptime(time_str, "%Y-%m-%d %H:%M")
        epoch = datetime(2000, 1, 1)
        return int((dt - epoch).total_seconds() // 60)
    
    def minutes_to_month(minutes):
        dt = datetime(2000, 1, 1) + timedelta(minutes=minutes)
        return (dt.year, dt.month)
    
    def minutes_in_month(year, month):
        if month == 2:
            if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0):
                return 29
            return 28
        elif month in [4, 6, 9, 11]:
            return 30
        return 31
    
    def month_range(year, month):
        dt_start = datetime(year, month, 1)
        total_minutes = minutes_in_month(year, month) * 1440
        start_min = int((dt_start - datetime(2000, 1, 1)).total_seconds() // 60)
        return start_min, start_min + total_minutes - 1
    
    # Find bad minutes
    bad_minutes = set()
    probe_reports = defaultdict(list)
    
    for report in reports:
        probe = report["probe"]
        start = time_to_minutes(report["start"])
        end = time_to_minutes(report["end"])
        probe_reports[probe].append((start, end))
    
    # Count probes reporting bad at each minute
    all_minutes = set()
    for probe, intervals in probe_reports.items():
        for start, end in intervals:
            for minute in range(start, end + 1):
                all_minutes.add(minute)
    
    for minute in all_minutes:
        count = 0
        for probe, intervals in probe_reports.items():
            for start, end in intervals:
                if start <= minute <= end:
                    count += 1
                    break
        if count >= quorum:
            bad_minutes.add(minute)
    
    # Form stretches and incidents
    if bad_minutes:
        sorted_bad = sorted(bad_minutes)
        stretches = []
        current_stretch = [sorted_bad[0]]
        
        for i in range(1, len(sorted_bad)):
            if sorted_bad[i] - sorted_bad[i-1] <= join_gap + 1:
                current_stretch.append(sorted_bad[i])
            else:
                stretches.append(current_stretch)
                current_stretch = [sorted_bad[i]]
        stretches.append(current_stretch)
        
        incidents = []
        for stretch in stretches:
            incident_start = stretch[0]
            incident_end = stretch[-1]
            incident_length = incident_end - incident_start + 1
            if incident_length >= min_length:
                incidents.append((incident_start, incident_end))
    else:
        incidents = []
    
    # Find valid maintenance windows
    valid_windows = []
    for window in maintenance:
        announced = time_to_minutes(window["announced"])
        start = time_to_minutes(window["start"])
        if start - announced >= notice * 60:
            end = time_to_minutes(window["end"])
            valid_windows.append((start, end - 1))
    
    # Calculate per-month stats
    result_months = []
    total_service_time = 0
    total_down_time = 0
    
    for year, month in report_months:
        month_start, month_end = month_range(year, month)
        
        # Count excused minutes (up to allowance)
        excused_minutes_set = set()
        for window_start, window_end in valid_windows:
            for minute in range(max(window_start, month_start), min(window_end, month_end) + 1):
                excused_minutes_set.add(minute)
        
        # Sort and take first allowance minutes
        excused_sorted = sorted(excused_minutes_set)
        excused_minutes = set(excused_sorted[:allowance])
        
        # Count down time in this month
        down_time = 0
        incidents_in_month = 0
        
        for inc_start, inc_end in incidents:
            if inc_start > month_end:
                break
            if inc_end < month_start:
                continue
            
            if inc_start >= month_start:
                incidents_in_month += 1
            
            overlap_start = max(inc_start, month_start)
            overlap_end = min(inc_end, month_end)
            for minute in range(overlap_start, overlap_end + 1):
                if minute not in excused_minutes:
                    down_time += 1
        
        # Service time = all minutes - excused minutes
        service_time = (month_end - month_start + 1) - len(excused_minutes)
        
        if service_time > 0:
            availability = ((service_time - down_time) * 100000) // service_time
        else:
            availability = None
        
        result_months.append({
            "month": f"{year:04d}-{month:02d}",
            "incidents": incidents_in_month,
            "excused": len(excused_minutes),
            "down": down_time,
            "availability": availability
        })
        
        total_service_time += service_time
        total_down_time += down_time
    
    if total_service_time > 0:
        overall = ((total_service_time - total_down_time) * 100000) // total_service_time
    else:
        overall = None
    
    return {
        "months": result_months,
        "overall": overall
    }
