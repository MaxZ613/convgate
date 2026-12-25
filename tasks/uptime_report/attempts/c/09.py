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
    current_year, current_month = year, month
    for _ in range(months):
        start = datetime(current_year, current_month, 1)
        if current_month == 12:
            end = datetime(current_year + 1, 1, 1)
            current_year += 1
            current_month = 1
        else:
            end = datetime(current_year, current_month + 1, 1)
            current_month += 1
        month_boundaries.append((start, end, f"{start.year:04d}-{start.month:02d}"))
    
    # Parse reports and find bad minutes
    bad_minutes = set()
    if reports:
        for report in reports:
            probe = report["probe"]
            start = datetime.strptime(report["start"], "%Y-%m-%d %H:%M")
            end = datetime.strptime(report["end"], "%Y-%m-%d %H:%M")
            current = start
            while current <= end:
                bad_minutes.add((current, probe))
                current += timedelta(minutes=1)
    
    # Count probes per minute
    minute_probe_count = defaultdict(int)
    for minute, probe in bad_minutes:
        minute_probe_count[minute] += 1
    
    # Find stretches where quorum probes report issues
    down_minutes_all = sorted([m for m in minute_probe_count if minute_probe_count[m] >= quorum])
    
    # Join stretches with join_gap
    incidents = []
    if down_minutes_all:
        current_incident_start = down_minutes_all[0]
        current_incident_end = down_minutes_all[0]
        
        for minute in down_minutes_all[1:]:
            gap = (minute - current_incident_end).total_seconds() // 60
            if gap <= join_gap:
                current_incident_end = minute
            else:
                # End current incident
                incident_length = int((current_incident_end - current_incident_start).total_seconds() // 60) + 1
                if incident_length >= min_length:
                    incidents.append((current_incident_start, current_incident_end))
                current_incident_start = minute
                current_incident_end = minute
        
        # Don't forget the last incident
        incident_length = int((current_incident_end - current_incident_start).total_seconds() // 60) + 1
        if incident_length >= min_length:
            incidents.append((current_incident_start, current_incident_end))
    
    # Parse and validate maintenance windows
    valid_windows = []
    for window in maintenance:
        start = datetime.strptime(window["start"], "%Y-%m-%d %H:%M")
        end = datetime.strptime(window["end"], "%Y-%m-%d %H:%M")
        announced = datetime.strptime(window["announced"], "%Y-%m-%d %H:%M")
        
        # Check if announced notice hours before start
        if announced + timedelta(hours=notice) <= start:
            valid_windows.append((start, end))
    
    # Mark excused minutes per month
    month_excused = defaultdict(set)
    for start, end in valid_windows:
        current = start
        while current < end:
            # Find which month this minute belongs to
            for month_start, month_end, month_str in month_boundaries:
                if month_start <= current < month_end:
                    month_excused[month_str].add(current)
                    break
            current += timedelta(minutes=1)
    
    # Limit excused minutes per month to allowance
    for month_str in month_excused:
        if len(month_excused[month_str]) > allowance:
            excused_list = sorted(month_excused[month_str])
            month_excused[month_str] = set(excused_list[:allowance])
    
    # Calculate results per month
    result_months = []
    overall_service_time = 0
    overall_down_time = 0
    
    for month_start, month_end, month_str in month_boundaries:
        # Total minutes in month
        total_minutes = int((month_end - month_start).total_seconds() // 60)
        
        # Excused minutes
        excused_count = len(month_excused[month_str])
        service_time = total_minutes - excused_count
        
        # Count down time in this month
        down_time = 0
        for incident_start, incident_end in incidents:
            # Find overlap with month
            overlap_start = max(incident_start, month_start)
            overlap_end = min(incident_end, month_end - timedelta(minutes=1))
            
            if overlap_start <= overlap_end:
                overlap_minutes = int((overlap_end - overlap_start).total_seconds() // 60) + 1
                # Subtract excused time
                for minute in range(overlap_minutes):
                    current_minute = overlap_start + timedelta(minutes=minute)
                    if current_minute not in month_excused[month_str]:
                        down_time += 1
        
        # Count incidents whose first minute is in this month
        incident_count = sum(1 for start, _ in incidents if month_start <= start < month_end)
        
        # Calculate availability
        if service_time > 0:
            availability = int((service_time - down_time) * 100000 // service_time)
        else:
            availability = None
        
        result_months.append({
            "month": month_str,
            "incidents": incident_count,
            "excused": excused_count,
            "down": down_time,
            "availability": availability
        })
        
        overall_service_time += service_time
        overall_down_time += down_time
    
    # Calculate overall availability
    if overall_service_time > 0:
        overall = int((overall_service_time - overall_down_time) * 100000 // overall_service_time)
    else:
        overall = None
    
    return {
        "months": result_months,
        "overall": overall
    }
