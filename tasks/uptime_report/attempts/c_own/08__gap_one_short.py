import json
from datetime import datetime, timedelta
from collections import defaultdict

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
    first_year, first_month_num = map(int, first_month.split("-"))
    
    # Generate all months in the report period
    report_months = []
    year, month = first_year, first_month_num
    for _ in range(months_count):
        report_months.append((year, month))
        month += 1
        if month > 12:
            month = 1
            year += 1
    
    def parse_time(time_str):
        return datetime.strptime(time_str, "%Y-%m-%d %H:%M")
    
    def get_month_range(year, month):
        start = datetime(year, month, 1, 0, 0)
        if month == 12:
            end = datetime(year + 1, 1, 1, 0, 0)
        else:
            end = datetime(year, month + 1, 1, 0, 0)
        return start, end
    
    def time_to_minute(dt):
        """Convert datetime to minute number from epoch"""
        epoch = datetime(2000, 1, 1, 0, 0)
        return int((dt - epoch).total_seconds() // 60)
    
    # Find all bad minutes (where >= quorum probes report issues)
    bad_minutes = set()
    probe_reports = defaultdict(list)
    
    for report in reports:
        probe = report["probe"]
        start = parse_time(report["start"])
        end = parse_time(report["end"])
        start_min = time_to_minute(start)
        end_min = time_to_minute(end)
        probe_reports[probe].append((start_min, end_min))
    
    # Find minutes where >= quorum probes report issues
    all_minutes = set()
    for probe, intervals in probe_reports.items():
        for start_min, end_min in intervals:
            for m in range(start_min, end_min + 1):
                all_minutes.add(m)
    
    for minute in all_minutes:
        count = 0
        for probe, intervals in probe_reports.items():
            for start_min, end_min in intervals:
                if start_min <= minute <= end_min:
                    count += 1
                    break
        if count >= quorum:
            bad_minutes.add(minute)
    
    # Find incidents from bad minutes
    if bad_minutes:
        sorted_bad = sorted(bad_minutes)
        incidents = []
        current_incident_start = sorted_bad[0]
        current_incident_end = sorted_bad[0]
        
        for minute in sorted_bad[1:]:
            if minute - current_incident_end <= join_gap:
                current_incident_end = minute
            else:
                if current_incident_end - current_incident_start + 1 >= min_length:
                    incidents.append((current_incident_start, current_incident_end))
                current_incident_start = minute
                current_incident_end = minute
        
        if current_incident_end - current_incident_start + 1 >= min_length:
            incidents.append((current_incident_start, current_incident_end))
    else:
        incidents = []
    
    # Process maintenance windows
    valid_maintenance = []
    for window in maintenance:
        start = parse_time(window["start"])
        announced = parse_time(window["announced"])
        
        if (start - announced).total_seconds() / 3600 >= notice:
            end = parse_time(window["end"])
            start_min = time_to_minute(start)
            end_min = time_to_minute(end)
            valid_maintenance.append((start_min, end_min - 1))
    
    # Calculate per-month stats
    result_months = []
    overall_service_time = 0
    overall_down_time = 0
    
    for year, month in report_months:
        month_start, month_end = get_month_range(year, month)
        month_start_min = time_to_minute(month_start)
        month_end_min = time_to_minute(month_end) - 1
        
        total_minutes = month_end_min - month_start_min + 1
        
        # Find excused minutes in this month
        excused_minutes = []
        for start_min, end_min in valid_maintenance:
            overlap_start = max(start_min, month_start_min)
            overlap_end = min(end_min, month_end_min)
            if overlap_start <= overlap_end:
                for m in range(overlap_start, overlap_end + 1):
                    excused_minutes.append(m)
        
        # Sort and take earliest `allowance` minutes
        excused_minutes = sorted(set(excused_minutes))[:allowance]
        excused_set = set(excused_minutes)
        excused_count = len(excused_set)
        service_time = total_minutes - excused_count
        
        # Find incidents and down time in this month
        month_incidents = 0
        down_time = 0
        
        for inc_start, inc_end in incidents:
            if inc_start <= month_end_min:
                if inc_start >= month_start_min:
                    month_incidents += 1
                
                overlap_start = max(inc_start, month_start_min)
                overlap_end = min(inc_end, month_end_min)
                if overlap_start <= overlap_end:
                    for m in range(overlap_start, overlap_end + 1):
                        if m not in excused_set:
                            down_time += 1
        
        if service_time > 0:
            availability = ((service_time - down_time) * 100000) // service_time
        else:
            availability = None
        
        result_months.append({
            "month": f"{year:04d}-{month:02d}",
            "incidents": month_incidents,
            "excused": excused_count,
            "down": down_time,
            "availability": availability
        })
        
        overall_service_time += service_time
        overall_down_time += down_time
    
    if overall_service_time > 0:
        overall_availability = ((overall_service_time - overall_down_time) * 100000) // overall_service_time
    else:
        overall_availability = None
    
    return {
        "months": result_months,
        "overall": overall_availability
    }
