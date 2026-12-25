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
    
    # Parse dates
    def parse_time(s):
        return datetime.strptime(s, "%Y-%m-%d %H:%M")
    
    def time_to_minutes(dt):
        """Convert datetime to minutes since epoch"""
        epoch = datetime(2000, 1, 1)
        return int((dt - epoch).total_seconds() // 60)
    
    def minutes_to_time(minutes):
        """Convert minutes since epoch to datetime"""
        epoch = datetime(2000, 1, 1)
        return epoch + timedelta(minutes=minutes)
    
    # Get month boundaries
    first_dt = parse_time(first_month + "-01 00:00")
    report_start_minute = time_to_minutes(first_dt)
    
    # Calculate end of report period
    curr_dt = first_dt
    for _ in range(months - 1):
        if curr_dt.month == 12:
            curr_dt = curr_dt.replace(year=curr_dt.year + 1, month=1)
        else:
            curr_dt = curr_dt.replace(month=curr_dt.month + 1)
    
    # Get end of last month
    if curr_dt.month == 12:
        end_dt = curr_dt.replace(year=curr_dt.year + 1, month=1, day=1)
    else:
        end_dt = curr_dt.replace(month=curr_dt.month + 1, day=1)
    
    report_end_minute = time_to_minutes(end_dt)
    
    # Find bad minutes (at least quorum probes reporting down)
    bad_minutes = set()
    for report in reports:
        start = time_to_minutes(parse_time(report["start"]))
        end = time_to_minutes(parse_time(report["end"]))
        probe = report["probe"]
        for minute in range(start, end + 1):
            bad_minutes.add((minute, probe))
    
    # Count probes per minute
    minute_probe_count = defaultdict(int)
    for minute, probe in bad_minutes:
        minute_probe_count[minute] += 1
    
    # Find stretches and incidents
    bad_minute_set = {m for m in minute_probe_count if minute_probe_count[m] >= quorum}
    
    incidents = []
    if bad_minute_set:
        sorted_bad = sorted(bad_minute_set)
        current_incident_start = sorted_bad[0]
        current_incident_end = sorted_bad[0]
        
        for minute in sorted_bad[1:]:
            if minute - current_incident_end <= join_gap:
                current_incident_end = minute
            else:
                # End current incident
                if current_incident_end - current_incident_start + 1 >= min_length:
                    incidents.append((current_incident_start, current_incident_end))
                current_incident_start = minute
                current_incident_end = minute
        
        # Don't forget last incident
        if current_incident_end - current_incident_start + 1 >= min_length:
            incidents.append((current_incident_start, current_incident_end))
    
    # Find valid maintenance windows
    valid_windows = []
    for window in maintenance:
        start = time_to_minutes(parse_time(window["start"]))
        end = time_to_minutes(parse_time(window["end"]))
        announced = time_to_minutes(parse_time(window["announced"]))
        
        if announced + notice * 60 <= start:
            valid_windows.append((start, end))
    
    # Build results for each month
    result_months = []
    for month_offset in range(months):
        curr_dt = first_dt
        for _ in range(month_offset):
            if curr_dt.month == 12:
                curr_dt = curr_dt.replace(year=curr_dt.year + 1, month=1)
            else:
                curr_dt = curr_dt.replace(month=curr_dt.month + 1)
        
        month_str = curr_dt.strftime("%Y-%m")
        month_start = time_to_minutes(curr_dt)
        
        if curr_dt.month == 12:
            next_month_dt = curr_dt.replace(year=curr_dt.year + 1, month=1)
        else:
            next_month_dt = curr_dt.replace(month=curr_dt.month + 1)
        month_end = time_to_minutes(next_month_dt)
        
        # Count excused minutes (up to allowance)
        excused_minutes_in_month = []
        for start, end in valid_windows:
            for minute in range(max(start, month_start), min(end, month_end)):
                excused_minutes_in_month.append(minute)
        
        excused_minutes_in_month = sorted(set(excused_minutes_in_month))
        excused_count = min(len(excused_minutes_in_month), allowance)
        excused_set = set(excused_minutes_in_month[:excused_count])
        
        # Service time is all minutes except excused
        service_time = (month_end - month_start) - excused_count
        
        # Down time is incident minutes in service time
        down_time = 0
        for inc_start, inc_end in incidents:
            for minute in range(max(inc_start, month_start), min(inc_end + 1, month_end)):
                if minute not in excused_set:
                    down_time += 1
        
        # Count incidents whose first minute is in this month
        incident_count = sum(1 for inc_start, _ in incidents 
                            if month_start <= inc_start < month_end)
        
        # Calculate availability
        if service_time > 0:
            availability = ((service_time - down_time) * 100000) // service_time
        else:
            availability = None
        
        result_months.append({
            "month": month_str,
            "incidents": incident_count,
            "excused": excused_count,
            "down": down_time,
            "availability": availability
        })
    
    # Calculate overall availability
    total_service_time = sum(m["down"] + (m["excused"] if m["availability"] is not None else 0) 
                             for m in result_months)
    # Recalculate properly
    total_service_time = 0
    total_down_time = 0
    for month_offset in range(months):
        curr_dt = first_dt
        for _ in range(month_offset):
            if curr_dt.month == 12:
                curr_dt = curr_dt.replace(year=curr_dt.year + 1, month=1)
            else:
                curr_dt = curr_dt.replace(month=curr_dt.month + 1)
        
        month_start = time_to_minutes(curr_dt)
        if curr_dt.month == 12:
            next_month_dt = curr_dt.replace(year=curr_dt.year + 1, month=1)
        else:
            next_month_dt = curr_dt.replace(month=curr_dt.month + 1)
        month_end = time_to_minutes(next_month_dt)
        
        excused_minutes_in_month = []
        for start, end in valid_windows:
            for minute in range(max(start, month_start), min(end, month_end)):
                excused_minutes_in_month.append(minute)
        
        excused_minutes_in_month = sorted(set(excused_minutes_in_month))
        excused_count = min(len(excused_minutes_in_month), allowance)
        excused_set = set(excused_minutes_in_month[:excused_count])
        
        service_time = (month_end - month_start) - excused_count
        total_service_time += service_time
        
        for inc_start, inc_end in incidents:
            for minute in range(max(inc_start, month_start), min(inc_end + 1, month_end)):
                if minute not in excused_set:
                    total_down_time += 1
    
    if total_service_time > 0:
        overall_availability = ((total_service_time - total_down_time) * 100000) // total_service_time
    else:
        overall_availability = None
    
    return {
        "months": result_months,
        "overall": overall_availability
    }
