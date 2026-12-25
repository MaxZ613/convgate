import json
import math
from typing import Any

def solve(data: dict) -> str:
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
    
    # Track when each zone was last watered (None if never)
    last_watered = {zone["name"]: None for zone in zones}
    
    # Track rain delay state
    rain_delay_until = 0  # No delay initially
    
    result = []
    
    for day in range(1, num_days + 1):
        if day in off_days and day <= rain_delay_until:
            rain_delay_until += 1
        day_status = "open"
        runs = []
        skipped = []
        put_off = []
        
        # Check if it's an off day
        if day in off_days:
            if rain[day - 1] >= rain_limit:
                rain_delay_until = day + rain_delay
            day_status = "off"
        # Check if it's a rain day or in rain delay
        elif rain[day - 1] >= rain_limit:
            day_status = "rain"
            # Count non-off days for rain delay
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
            if last_watered[zone["name"]] is None:
                # Never watered, check if first_due <= day
                if zone["first_due"] <= day:
                    due_zones.append(zone)
            else:
                # Check if interval has passed
                next_due = last_watered[zone["name"]] + zone["interval"]
                if next_due <= day:
                    due_zones.append(zone)
        
        # Calculate run times and determine skipped zones
        zone_run_times = {}
        for zone in due_zones:
            run_time = math.ceil(zone["minutes"] * percent / 100)
            
            # Subtract rain effect if not covered
            if not zone["covered"]:
                if last_watered[zone["name"]] is None:
                    rain_since = sum(rain[0:day])
                else:
                    rain_since = sum(rain[last_watered[zone["name"]]:day])
                run_time -= rain_since * minutes_per_mm
            
            if run_time < min_run:
                skipped.append(zone["name"])
                last_watered[zone["name"]] = day
            else:
                zone_run_times[zone["name"]] = run_time
        
        # Sort zones for placement
        due_zones_to_place = [z for z in due_zones if z["name"] in zone_run_times]
        
        def sort_key(zone):
            name = zone["name"]
            if last_watered[name] is None:
                first_due_day = zone["first_due"]
            else:
                first_due_day = last_watered[name] + zone["interval"]
            return (first_due_day, -zone_run_times[name], zones.index(zone))
        
        due_zones_to_place.sort(key=sort_key)
        
        # Place zones
        current_runs = []  # List of (start, end, flow)
        
        for zone in due_zones_to_place:
            run_time = zone_run_times[zone["name"]]
            
            # Find earliest start time
            earliest_start = open_time
            for start, end, _ in current_runs:
                earliest_start = max(earliest_start, end)
            
            # Try to place the zone
            placed = False
            for start_minute in range(earliest_start, close_time):
                end_minute = start_minute + run_time
                
                if end_minute > close_time:
                    break
                
                # Check max_zones constraint
                overlapping = sum(1 for s, e, _ in current_runs if not (e <= start_minute or s >= end_minute))
                if overlapping + 1 > max_zones:
                    continue
                
                # Check max_flow constraint
                overlapping_flow = sum(f for s, e, f in current_runs if not (e <= start_minute or s >= end_minute))
                if overlapping_flow + zone["flow"] > max_flow:
                    continue
                
                # Place the zone
                runs.append({
                    "zone": zone["name"],
                    "start": start_minute,
                    "end": end_minute
                })
                current_runs.append((start_minute, end_minute, zone["flow"]))
                last_watered[zone["name"]] = day
                placed = True
                break
            
            if not placed:
                put_off.append(zone["name"])
        
        result.append({
            "day": day,
            "status": "open",
            "runs": runs,
            "skipped": skipped,
            "put_off": put_off
        })
    
    return result
