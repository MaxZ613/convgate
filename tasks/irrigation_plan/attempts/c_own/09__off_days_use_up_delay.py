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
    
    # Track last watering day for each zone (0 means never watered)
    last_watered = {zone["name"]: 0 for zone in zones}
    
    # Track rain delay state
    rain_delay_until = -1
    
    result = []
    
    for day in range(1, num_days + 1):
        day_status = "open"
        runs = []
        skipped = []
        put_off = []
        
        # Check if it's an off day
        if day in off_days:
            if rain[day - 1] >= rain_limit:
                rain_delay_until = day + rain_delay
            day_status = "off"
        # Check if it's a rain day
        elif rain[day - 1] >= rain_limit:
            day_status = "rain"
            rain_delay_until = day + rain_delay
        # Check if we're in rain delay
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
            last_water_day = last_watered[zone["name"]]
            if last_water_day == 0:
                # Never watered, check first_due
                if day >= zone["first_due"]:
                    due_zones.append(zone)
            else:
                # Check if it's time for next watering
                next_due = last_water_day + zone["interval"]
                if day >= next_due:
                    due_zones.append(zone)
        
        # Calculate run times and filter
        active_zones = []
        for zone in due_zones:
            # Calculate run time
            run_time = math.ceil(zone["minutes"] * percent / 100)
            
            # Subtract rain effect if not covered
            if not zone["covered"]:
                last_water_day = last_watered[zone["name"]]
                total_rain = sum(rain[last_water_day:day])
                run_time -= total_rain * minutes_per_mm
            
            if run_time < min_run:
                skipped.append(zone["name"])
                last_watered[zone["name"]] = day
            else:
                active_zones.append((zone, run_time))
        
        # Sort active zones
        # 1. earliest first_due (or last watered) day first
        # 2. longer run time first
        # 3. original order
        def sort_key(item):
            zone, run_time = item
            last_water_day = last_watered[zone["name"]]
            if last_water_day == 0:
                due_day = zone["first_due"]
            else:
                due_day = last_water_day + zone["interval"]
            zone_index = next(i for i, z in enumerate(zones) if z["name"] == zone["name"])
            return (due_day, -run_time, zone_index)
        
        active_zones.sort(key=sort_key)
        
        # Place zones
        current_time = open_time
        running_zones = []  # List of (end_time, flow)
        
        for zone, run_time in active_zones:
            # Find earliest valid start time
            start_time = current_time
            
            # Check constraints
            placed = False
            for attempt_start in range(start_time, close_time):
                end_time = attempt_start + run_time
                
                if end_time > close_time:
                    break
                
                # Check max_zones and max_flow constraints
                # Count concurrent zones at any point during [attempt_start, end_time)
                concurrent_zones = 1
                concurrent_flow = zone["flow"]
                valid = True
                
                for check_time in range(attempt_start, end_time):
                    zones_at_time = sum(1 for et, _ in running_zones if et > check_time)
                    flow_at_time = sum(f for et, f in running_zones if et > check_time)
                    
                    if zones_at_time + 1 > max_zones or flow_at_time + zone["flow"] > max_flow:
                        valid = False
                        break
                
                if valid:
                    runs.append({
                        "zone": zone["name"],
                        "start": attempt_start,
                        "end": end_time
                    })
                    running_zones.append((end_time, zone["flow"]))
                    last_watered[zone["name"]] = day
                    placed = True
                    break
            
            if not placed:
                put_off.append(zone["name"])
        
        result.append({
            "day": day,
            "status": day_status,
            "runs": runs,
            "skipped": skipped,
            "put_off": put_off
        })
    
    return result
