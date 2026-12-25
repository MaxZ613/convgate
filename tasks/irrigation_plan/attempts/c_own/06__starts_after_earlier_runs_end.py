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
    rain_delay_until = 0  # day number (0 means no delay)
    
    result = []
    
    for day_num in range(1, num_days + 1):
        if day_num in off_days and day_num <= rain_delay_until:
            rain_delay_until += 1
        day_rain = rain[day_num - 1]
        
        # Check if this is an off day
        if day_num in off_days:
            if rain[day_num - 1] >= rain_limit:
                rain_delay_until = day_num + rain_delay
            result.append({
                "day": day_num,
                "status": "off",
                "runs": [],
                "skipped": [],
                "put_off": []
            })
            continue
        
        # Check if we're still in rain delay
        if rain_delay_until >= day_num and day_rain < rain_limit:
            result.append({
                "day": day_num,
                "status": "rain",
                "runs": [],
                "skipped": [],
                "put_off": []
            })
            continue
        
        # Check if today is a rain day
        if day_rain >= rain_limit:
            rain_delay_until = day_num + rain_delay
            result.append({
                "day": day_num,
                "status": "rain",
                "runs": [],
                "skipped": [],
                "put_off": []
            })
            continue
        
        # This is an open day
        # Find due zones and calculate their run times
        due_zones = []
        
        for zone in zones:
            zone_name = zone["name"]
            first_due = zone["first_due"]
            interval = zone["interval"]
            
            # Check if zone is due
            is_due = False
            if last_watered[zone_name] is None:
                is_due = day_num >= first_due
            else:
                days_since = day_num - last_watered[zone_name]
                is_due = days_since >= interval
            
            if not is_due:
                continue
            
            # Calculate run time
            base_minutes = math.ceil(zone["minutes"] * percent / 100)
            
            # Calculate rain reduction
            rain_reduction = 0
            if not zone["covered"]:
                if last_watered[zone_name] is None:
                    # Rain from day 1 to current day
                    rain_reduction = sum(rain[0:day_num]) * minutes_per_mm
                else:
                    # Rain from day after last watering to current day
                    rain_reduction = sum(rain[last_watered[zone_name]:day_num]) * minutes_per_mm
            
            run_time = base_minutes - rain_reduction
            
            if run_time < min_run:
                # Skip this zone
                due_zones.append((zone_name, zone, run_time, True))  # True = skip
            else:
                due_zones.append((zone_name, zone, run_time, False))  # False = don't skip
        
        # Sort due zones
        # First by: earliest due day, then by longest run time, then by order in zones
        def sort_key(item):
            zone_name, zone, run_time, skip = item
            first_due = zone["first_due"]
            if last_watered[zone_name] is None:
                due_day = first_due
            else:
                due_day = last_watered[zone_name] + zone["interval"]
            
            zone_index = next(i for i, z in enumerate(zones) if z["name"] == zone_name)
            return (due_day, -run_time, zone_index)
        
        due_zones.sort(key=sort_key)
        
        # Separate skipped and to-be-scheduled zones
        skipped_names = [z["name"] for z in zones if any(skip and name == z["name"] for name, _, _, skip in due_zones)]
        to_schedule = [(name, zone, run_time) for name, zone, run_time, skip in due_zones if not skip]
        
        for name in skipped_names:
            last_watered[name] = day_num
        # Schedule zones
        runs = []
        put_off = []
        current_time = open_time
        active_zones = {}  # {start_time: (end_time, flow)}
        
        for zone_name, zone, run_time in to_schedule:
            flow = zone["flow"]
            
            # Find earliest start time
            start_time = current_time
            end_time = start_time + run_time
            
            # Check constraints and find valid start time
            placed = False
            for attempt_start in range(start_time, close_time):
                attempt_end = attempt_start + run_time
                
                if attempt_end > close_time:
                    break
                
                # Check max_zones constraint
                overlapping = sum(1 for run in runs if run["start"] < attempt_end and run["end"] > attempt_start)
                if overlapping >= max_zones:
                    continue
                
                # Check max_flow constraint
                overlapping_flow = sum(f for s, e, f in [
                    (s, e, f) for (s, _), (e, f) in active_zones.items()
                    if s < attempt_end and e > attempt_start
                ])
                if overlapping_flow + flow > max_flow:
                    continue
                
                # This start time works
                active_zones[attempt_start, zone_name] = (attempt_end, flow)
                runs.append({
                    "zone": zone_name,
                    "start": attempt_start,
                    "end": attempt_end
                })
                last_watered[zone_name] = day_num
                current_time = attempt_end
                placed = True
                break
            
            if not placed:
                put_off.append(zone_name)
        
        result.append({
            "day": day_num,
            "status": "open",
            "runs": runs,
            "skipped": skipped_names,
            "put_off": put_off
        })
    
    return result
