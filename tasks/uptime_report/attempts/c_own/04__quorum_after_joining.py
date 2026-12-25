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
    year, month = map(int, first_month.split("-"))
    
    # Generate month boundaries
    month_ranges = []
    current_year, current_month = year, month
    for _ in range(months):
        start_date = datetime(current_year, current_month, 1)
        if current_month == 12:
            end_date = datetime(current_year + 1, 1, 1)
            current_year += 1
            current_month = 1
        else:
            end_date = datetime(current_year, current_month + 1, 1)
            current_month += 1
        month_ranges.append((start_date, end_date))
    
    # Parse reports and find bad minutes
    bad_minutes = defaultdict(set)  # minute_timestamp -> set of probe names
    
    for report in reports:
        probe = report["probe"]
        start = datetime.strptime(report["start"], "%Y-%m-%d %H:%M")
        end = datetime.strptime(report["end"], "%Y-%m-%d %H:%M")
        
        current = start
        while current <= end:
            bad_minutes[current].add(probe)
            current += timedelta(minutes=1)
    
    # Find incidents
    all_bad_times = sorted(bad_minutes.keys())
    incidents = []  # List of (start_time, end_time)
    
    if all_bad_times:
        incident_start = all_bad_times[0]
        incident_end = all_bad_times[0]
        
        for i in range(1, len(all_bad_times)):
            current_time = all_bad_times[i]
            gap = (current_time - incident_end).total_seconds() // 60
            
            if gap <= join_gap + 1:
                incident_end = current_time
            else:
                # End current incident
                incident_length = (incident_end - incident_start).total_seconds() // 60 + 1
                if incident_length >= min_length:
                    incidents.append((incident_start, incident_end))
                incident_start = current_time
                incident_end = current_time
        
        # Don't forget last incident
        incident_length = (incident_end - incident_start).total_seconds() // 60 + 1
        if incident_length >= min_length:
            incidents.append((incident_start, incident_end))
    
    # Filter incidents by quorum
    incidents_filtered = []
    for start, end in incidents:
        current = start
        is_valid = True
        while current <= end:
            if len(bad_minutes[current]) < quorum:
                is_valid = False
                break
            current += timedelta(minutes=1)
        if is_valid:
            incidents_filtered.append((start, end))
    
    incidents = incidents_filtered
    
    # Process maintenance windows
    valid_windows = []
    for window in maintenance:
        start = datetime.strptime(window["start"], "%Y-%m-%d %H:%M")
        end = datetime.strptime(window["end"], "%Y-%m-%d %H:%M")
        announced = datetime.strptime(window["announced"], "%Y-%m-%d %H:%M")
        
        if announced + timedelta(hours=notice) <= start:
            valid_windows.append((start, end))
    
    # Calculate per-month statistics
    result_months = []
    total_service_time = 0
    total_down_time = 0
    
    for month_idx, (month_start, month_end) in enumerate(month_ranges):
        month_str = f"{month_start.year:04d}-{month_start.month:02d}"
        
        # Count service minutes (all minutes in month)
        total_minutes_in_month = int((month_end - month_start).total_seconds() // 60)
        
        # Find excused minutes in this month
        excused_minutes = set()
        for window_start, window_end in valid_windows:
            current = max(window_start, month_start)
            end = min(window_end, month_end)
            while current < end:
                excused_minutes.add(current)
                current += timedelta(minutes=1)
        
        # Sort excused minutes and limit by allowance
        excused_list = sorted(excused_minutes)[:allowance]
        excused_set = set(excused_list)
        excused_count = len(excused_set)
        
        # Service time is total minutes minus excused
        service_time = total_minutes_in_month - excused_count
        
        # Find down time in this month (incidents minus excused)
        down_time = 0
        incidents_in_month = 0
        
        for inc_start, inc_end in incidents:
            if inc_start < month_end and inc_end >= month_start:
                incidents_in_month += inc_start >= month_start
                current = max(inc_start, month_start)
                while current <= min(inc_end, month_end - timedelta(minutes=1)):
                    if current not in excused_set:
                        down_time += 1
                    current += timedelta(minutes=1)
        
        # Calculate availability
        if service_time > 0:
            availability = ((service_time - down_time) * 100000) // service_time
        else:
            availability = None
        
        result_months.append({
            "month": month_str,
            "incidents": incidents_in_month,
            "excused": excused_count,
            "down": down_time,
            "availability": availability
        })
        
        total_service_time += service_time
        total_down_time += down_time
    
    # Calculate overall availability
    if total_service_time > 0:
        overall = (total_service_time - total_down_time) * 100000 // total_service_time
    else:
        overall = None
    
    return {
        "months": result_months,
        "overall": overall
    }
