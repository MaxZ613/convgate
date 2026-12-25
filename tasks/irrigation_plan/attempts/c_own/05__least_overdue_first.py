import json
import math
from typing import Any

def solve(data: dict[str, Any]) -> str:
    rain = data["rain"]
    off_days = set(data["off_days"])
    rain_limit = data["rain_limit"]
    rain_delay = data["rain_delay"]
    open_time = data["open"]
    close_time = data["close"]
    max_zones = data["max_zones"]
    max_flow = data["max_flow"]
    percent = data["percent"]
    minutes_per_mm = data["minutes_per_mm"]
    min_run = data["min_run"]
    zones = data["zones"]
    
    num_days = len(rain)
    
    # Track when each zone was last watered
    last_watered = {zone["name"]: 0 for zone in zones}
    
    # Track rain delay
    rain_delay_until = 0
    
    result = []
    zone_order = {z["name"]: i for i, z in enumerate(zones)}
    
    for day in range(1, num_days + 1):
        if day in off_days and day <= rain_delay_until:
            rain_delay_until += 1
        day_status = None
        
        # Check if it's an off day
        if day in off_days:
            if rain[day - 1] >= rain_limit:
                rain_delay_until = day + rain_delay
            day_status = "off"
        # Check if it's a rain day
        elif rain[day - 1] >= rain_limit:
            day_status = "rain"
            rain_delay_until = day + rain_delay
        elif day <= rain_delay_until:
            day_status = "rain"
        else:
            day_status = "open"
        
        if day_status != "open":
            result.append({
                "day": day,
                "status": day_status,
                "runs": [],
                "skipped": [],
                "put_off": []
            })
            continue
        
        # Find due zones
        due_zones = []
        for zone in zones:
            zone_name = zone["name"]
            first_due = zone["first_due"]
            interval = zone["interval"]
            
            is_due = False
            if last_watered[zone_name] == 0:
                is_due = day >= first_due
            else:
                is_due = (day - last_watered[zone_name]) >= interval
            
            if is_due:
                due_since = last_watered[zone_name] if last_watered[zone_name] > 0 else first_due
                due_since = day - (last_watered[zone_name] + interval) if last_watered[zone_name] > 0 else day - first_due
                if last_watered[zone_name] == 0:
                    due_since = day - first_due
                else:
                    due_since = day - (last_watered[zone_name] + interval)
                due_zones.append((zone, due_since))
        
        # Calculate run times
        active_zones = []
        skipped = []
        
        for zone, days_overdue in due_zones:
            run_time = math.ceil(zone["minutes"] * percent / 100)
            
            if not zone["covered"]:
                if last_watered[zone["name"]] == 0:
                    rain_start_day = 1
                else:
                    rain_start_day = last_watered[zone["name"]] + 1
                
                rain_sum = sum(rain[rain_start_day - 1:day])
                run_time -= rain_sum * minutes_per_mm
            
            if run_time >= min_run:
                active_zones.append((zone, days_overdue, run_time))
            else:
                skipped.append(zone["name"])
                last_watered[zone["name"]] = day
        
        # Sort by: days_overdue (asc), run_time (desc), zone order
        active_zones.sort(key=lambda x: (x[1], -x[2], zone_order[x[0]["name"]]))
        
        # Schedule zones
        runs = []
        put_off = []
        scheduled = []  # List of (start, end, zone_name, flow)
        
        for zone, _, run_time in active_zones:
            zone_name = zone["name"]
            flow = zone["flow"]
            
            best_start = None
            
            # Try to find a start time
            for start in range(max([open_time] + [run[0] for run in scheduled]), close_time):
                end = start + run_time
                
                if end > close_time:
                    continue
                
                # Check how many zones are running at any point during [start, end)
                overlapping = [s for s, e, _, _ in scheduled if not (e <= start or s >= end)]
                
                if len(overlapping) >= max_zones:
                    continue
                
                # Check flow
                total_flow = sum(f for s, e, _, f in scheduled if not (s >= end or e <= start))
                total_flow += flow
                
                if total_flow > max_flow:
                    continue
                
                best_start = start
                break
            
            if best_start is not None:
                end_time = best_start + run_time
                runs.append({"zone": zone_name, "start": best_start, "end": end_time})
                scheduled.append((best_start, end_time, zone_name, flow))
                last_watered[zone_name] = day
            else:
                put_off.append(zone_name)
        
        result.append({
            "day": day,
            "status": "open",
            "runs": runs,
            "skipped": skipped,
            "put_off": put_off
        })
    
    return result
