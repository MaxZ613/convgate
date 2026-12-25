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
    
    # Generate all months in the report
    report_months = []
    year, month = first_year, first_month_num
    for _ in range(months):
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
    
    # Find all bad minutes (where >= quorum probes report)
    bad_minutes = set()
    probe_reports = defaultdict(list)
    
    for report in reports:
        probe = report["probe"]
        start = parse_time(report["start"])
        end = parse_time(report["end"])
        probe_reports[probe].append((start, end))
    
    # For each minute, count how many probes report it as bad
    all_start = min([parse_time(r["start"]) for r in reports] + [parse_time(m["start"]) for m in maintenance] + [datetime(2100, 1, 1)])
    all_end = max([parse_time(r["end"]) for r in reports] + [parse_time(m["end"]) for m in maintenance] + [datetime(2000, 1, 1)])
    
    if reports:
        all_start = min(parse_time(r["start"]) for r in reports)
        all_end = max(parse_time(r["end"]) for r in reports)
        
        current = all_start
        while current <= all_end:
            count = 0
            for probe, intervals in probe_reports.items():
                for start, end in intervals:
                    if start <= current <= end:
                        count += 1
                        break
            if count >= quorum:
                bad_minutes.add(current)
            current += timedelta(minutes=1)
    
    # Find incidents from bad minutes
    incidents = []
    if bad_minutes:
        sorted_bad = sorted(bad_minutes)
        incident_start = sorted_bad[0]
        incident_end = sorted_bad[0]
        
        for i in range(1, len(sorted_bad)):
            gap_minutes = (sorted_bad[i] - sorted_bad[i-1]).total_seconds() // 60
            if gap_minutes <= join_gap:
                incident_end = sorted_bad[i]
            else:
                # End current incident
                duration = (incident_end - incident_start).total_seconds() // 60 + 1
                if duration >= min_length:
                    incidents.append((incident_start, incident_end))
                incident_start = sorted_bad[i]
                incident_end = sorted_bad[i]
        
        # Last incident
        duration = (incident_end - incident_start).total_seconds() // 60 + 1
        if duration >= min_length:
            incidents.append((incident_start, incident_end))
    
    # Process maintenance windows
    valid_windows = []
    for window in maintenance:
        announced = parse_time(window["announced"])
        start = parse_time(window["start"])
        hours_before = (start - announced).total_seconds() / 3600
        if hours_before >= notice:
            valid_windows.append((parse_time(window["start"]), parse_time(window["end"])))
    
    # Calculate per-month stats
    result_months = []
    overall_service_time = 0
    overall_down_time = 0
    
    for year, month in report_months:
        month_start, month_end = get_month_range(year, month)
        
        # Minutes in this month
        days_in_month = (month_end - month_start).days
        total_minutes_in_month = days_in_month * 1440
        
        # Excused minutes (from valid maintenance windows)
        excused_minutes_set = set()
        for win_start, win_end in valid_windows:
            current = max(win_start, month_start)
            while current < min(win_end, month_end):
                excused_minutes_set.add(current)
                current += timedelta(minutes=1)
        
        # Only keep earliest allowance minutes
        excused_sorted = sorted(excused_minutes_set)[:allowance]
        excused_set = set(excused_sorted)
        excused_count = len(excused_set)
        
        # Down time in this month
        down_minutes = set()
        for inc_start, inc_end in incidents:
            current = max(inc_start, month_start)
            while current <= min(inc_end, month_end - timedelta(minutes=1)):
                if current not in excused_set:
                    down_minutes.add(current)
                current += timedelta(minutes=1)
        
        down_count = len(down_minutes)
        
        # Service time = total - excused
        service_time = total_minutes_in_month - excused_count
        
        # Incidents with first minute in this month
        incident_count = sum(1 for inc_start, _ in incidents if month_start <= inc_start < month_end)
        
        # Availability
        if service_time > 0:
            availability = ((service_time - down_count) * 100000) // service_time
        else:
            availability = None
        
        result_months.append({
            "month": f"{year:04d}-{month:02d}",
            "incidents": incident_count,
            "excused": excused_count,
            "down": down_count,
            "availability": availability
        })
        
        overall_service_time += service_time
        overall_down_time += down_count
    
    # Overall availability
    if overall_service_time > 0:
        overall_availability = ((overall_service_time - overall_down_time) * 100000) // overall_service_time
    else:
        overall_availability = None
    
    return {
        "months": result_months,
        "overall": overall_availability
    }
