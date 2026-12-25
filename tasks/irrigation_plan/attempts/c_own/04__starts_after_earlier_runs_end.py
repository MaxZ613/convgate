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
    rain_delay_until = 0  # day number (0-indexed, but stored as 1-indexed day numbers)
    
    result = []
    
    for day_num in range(1, num_days + 1):
        if day_num in off_days and day_num <= rain_delay_until:
            rain_delay_until += 1
        day_idx = day_num - 1
        current_rain = rain[day_idx]
        
        # Determine day status
        if day_num in off_days:
            if rain[day_num - 1] >= rain_limit:
                rain_delay_until = day_num + rain_delay
            status = "off"
            result.append({
                "day": day_num,
                "status": status,
                "runs": [],
                "skipped": [],
                "put_off": []
            })
            continue
        
        # Check if this is a rain day
        is_rain_day = current_rain >= rain_limit
        
        if is_rain_day:
            rain_delay_until = day_num + rain_delay
            status = "rain"
            result.append({
                "day": day_num,
                "status": status,
                "runs": [],
                "skipped": [],
                "put_off": []
            })
            continue
        
        # Check if we're still in rain delay
        if day_num <= rain_delay_until:
            status = "rain"
            result.append({
                "day": day_num,
                "status": status,
                "runs": [],
                "skipped": [],
                "put_off": []
            })
            continue
        
        # This is an open day
        status = "open"
        
        # Find due zones
        due_zones = []
        for zone in zones:
            zone_name = zone["name"]
            first_due = zone["first_due"]
            interval = zone["interval"]
            
            # Check if zone is due
            if last_watered[zone_name] is None:
                # Never watered, check if day >= first_due
                if day_num >= first_due:
                    due_zones.append((zone_name, zone, first_due))
            else:
                # Check if day >= last_watered + interval
                next_due = last_watered[zone_name] + interval
                if day_num >= next_due:
                    due_zones.append((zone_name, zone, next_due))
        
        # Calculate run times and filter out skipped zones
        zone_info = []  # (zone_name, zone, due_day, run_time, original_index)
        
        for zone_name, zone, due_day in due_zones:
            # Calculate run time
            base_minutes = zone["minutes"]
            run_time = math.ceil(base_minutes * percent / 100)
            
            # Subtract rain effect if not covered
            if not zone["covered"]:
                # Calculate rain since last watering
                if last_watered[zone_name] is None:
                    rain_start = 1
                else:
                    rain_start = last_watered[zone_name] + 1
                
                total_rain = sum(rain[i] for i in range(rain_start - 1, day_idx + 1))
                run_time -= total_rain * minutes_per_mm
            
            # Check if skipped
            if run_time < min_run:
                # Mark as watered (skipped)
                last_watered[zone_name] = day_num
            else:
                original_index = next(i for i, z in enumerate(zones) if z["name"] == zone_name)
                zone_info.append((zone_name, zone, due_day, run_time, original_index))
        
        # Sort by: due_day ascending, run_time descending, original_index ascending
        zone_info.sort(key=lambda x: (x[2], -x[3], x[4]))
        
        # Place zones
        runs = []
        put_off = []
        active_zones = []  # List of (start_time, end_time, flow)
        
        for zone_name, zone, due_day, run_time, _ in zone_info:
            flow = zone["flow"]
            
            # Find earliest start time
            start_time = open_time
            
            # Check against existing zones
            if active_zones:
                start_time = max(start_time, max(end_time for _, end_time, _ in active_zones))
            
            # Find the actual start time considering max_zones and max_flow
            end_time = start_time + run_time
            
            # Check if it fits within the window
            if end_time > close_time:
                put_off.append(zone_name)
                continue
            
            # Check constraints
            valid = False
            for attempt_start in range(start_time, close_time - run_time + 1):
                attempt_end = attempt_start + run_time
                
                if attempt_end > close_time:
                    break
                
                # Count zones active during this period
                overlapping = sum(1 for s, e, _ in active_zones if s < attempt_end and e > attempt_start)
                if overlapping + 1 > max_zones:
                    continue
                
                # Check max flow
                max_concurrent_flow = flow + sum(f for s, e, f in active_zones if s < attempt_end and e > attempt_start)
                if max_concurrent_flow > max_flow:
                    continue
                
                start_time = attempt_start
                end_time = attempt_end
                valid = True
                break
            
            if not valid:
                put_off.append(zone_name)
                continue
            
            # Place the zone
            runs.append({"zone": zone_name, "start": start_time, "end": end_time})
            active_zones.append((start_time, end_time, flow))
            last_watered[zone_name] = day_num
        
        # Collect skipped zones in order
        skipped = [z["name"] for z in zones if last_watered[z["name"]] == day_num and not any(r["zone"] == z["name"] for r in runs)]
        
        result.append({
            "day": day_num,
            "status": status,
            "runs": runs,
            "skipped": skipped,
            "put_off": put_off
        })
    
    return result
