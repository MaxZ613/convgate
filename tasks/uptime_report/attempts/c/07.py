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
    month_boundaries = []
    curr_year, curr_month = year, month
    for _ in range(months):
        start = datetime(curr_year, curr_month, 1)
        if curr_month == 12:
            end = datetime(curr_year + 1, 1, 1)
            curr_year += 1
            curr_month = 1
        else:
            end = datetime(curr_year, curr_month + 1, 1)
            curr_month += 1
        month_boundaries.append((start, end, f"{start.year:04d}-{start.month:02d}"))
    
    # Parse reports and find bad minutes
    bad_minutes = defaultdict(set)  # minute_timestamp -> set of probe names
    
    for report in reports:
        probe = report["probe"]
        start = datetime.strptime(report["start"], "%Y-%m-%d %H:%M")
        end = datetime.strptime(report["end"], "%Y-%m-%d %H:%M")
        
        curr = start
        while curr <= end:
            bad_minutes[curr].add(probe)
            curr += timedelta(minutes=1)
    
    # Find stretches of bad minutes (at least quorum probes down)
    bad_times = sorted([t for t in bad_minutes if len(bad_minutes[t]) >= quorum])
    
    # Group bad times into stretches
    stretches = []
    if bad_times:
        stretch_start = bad_times[0]
        stretch_end = bad_times[0]
        
        for t in bad_times[1:]:
            gap = (t - stretch_end).total_seconds() // 60
            if gap <= join_gap:
                stretch_end = t
            else:
                stretches.append((stretch_start, stretch_end))
                stretch_start = t
                stretch_end = t
        
        stretches.append((stretch_start, stretch_end))
    
    # Build incidents (stretches >= min_length)
    incidents = []
    for stretch_start, stretch_end in stretches:
        length = int((stretch_end - stretch_start).total_seconds() // 60) + 1
        if length >= min_length:
            incidents.append((stretch_start, stretch_end))
    
    # Parse and validate maintenance windows
    valid_windows = []
    for window in maintenance:
        start = datetime.strptime(window["start"], "%Y-%m-%d %H:%M")
        end = datetime.strptime(window["end"], "%Y-%m-%d %H:%M")
        announced = datetime.strptime(window["announced"], "%Y-%m-%d %H:%M")
        
        required_announcement = start - timedelta(hours=notice)
        if announced <= required_announcement:
            valid_windows.append((start, end))
    
    # Mark excused minutes per month
    month_results = []
    
    for month_start, month_end, month_str in month_boundaries:
        # Collect excused minutes in this month
        excused_set = set()
        
        for window_start, window_end in valid_windows:
            curr = max(window_start, month_start)
            while curr < window_end and curr < month_end:
                excused_set.add(curr)
                curr += timedelta(minutes=1)
        
        # Apply allowance
        excused_list = sorted(excused_set)
        excused_minutes = excused_list[:allowance]
        excused_set = set(excused_minutes)
        excused_count = len(excused_set)
        
        # Calculate service time and down time
        total_minutes = int((month_end - month_start).total_seconds() // 60)
        service_time = total_minutes - excused_count
        
        # Find down time in this month
        down_time = 0
        for inc_start, inc_end in incidents:
            # Find overlap with month and with service time
            overlap_start = max(inc_start, month_start)
            overlap_end = min(inc_end, month_end - timedelta(minutes=1))
            
            if overlap_start <= overlap_end:
                curr = overlap_start
                while curr <= overlap_end:
                    if curr not in excused_set:
                        down_time += 1
                    curr += timedelta(minutes=1)
        
        # Count incidents in this month
        incident_count = sum(1 for inc_start, inc_end in incidents if month_start <= inc_start < month_end)
        
        # Calculate availability
        if service_time > 0:
            availability = int((service_time - down_time) * 100000 // service_time)
        else:
            availability = None
        
        month_results.append({
            "month": month_str,
            "incidents": incident_count,
            "excused": excused_count,
            "down": down_time,
            "availability": availability
        })
    
    # Calculate overall availability
    total_service_time = sum(r["month"] != "" and int((datetime.strptime(r["month"] + "-01", "%Y-%m-%d") - timedelta(days=1)).total_seconds() // 60) or 0 for r in month_results)
    total_service_time = sum(m[1].day if (m[1].month == 1) else (datetime(m[0], m[1].month + 1 if m[1].month < 12 else 1, 1) - m[0]).days * 1440 for m in month_boundaries)
    total_service_time = sum(int((m[1] - m[0]).total_seconds() // 60) - r["excused"] for m, r in zip(month_boundaries, month_results))
    total_down_time = sum(r["down"] for r in month_results)
    
    if total_service_time > 0:
        overall_availability = int(total_down_time * 100000 // total_service_time)
        overall_availability = int((total_service_time - total_down_time) * 100000 // total_service_time)
    else:
        overall_availability = None
    
    return {
        "months": month_results,
        "overall": overall_availability
    }
