import json
import math
from collections import defaultdict

def solve(data):
    rain = data["rain"]
    off_days_set = set(data["off_days"])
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
    
    # Track when each zone was last watered (None if not yet watered)
    last_watered = {zone["name"]: None for zone in zones}
    
    # Track rain delay state
    rain_delay_until = -1  # Days affected by rain delay
    
    result = []
    
    for day in range(1, num_days + 1):
        if day in off_days_set and day <= rain_delay_until:
            rain_delay_until += 1
        day_status = None
        runs = []
        skipped = []
        put_off = []
        
        # Check if it's an off day
        if day in off_days_set:
            if rain[day - 1] >= rain_limit:
                rain_delay_until = day + rain_delay
            day_status = "off"
        else:
            # Check for rain and update delay
            if rain[day - 1] >= rain_limit:
                rain_delay_until = day + rain_delay
                day_status = "rain"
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
            if zone["first_due"] > day:
                continue
            
            last_water_day = last_watered[zone["name"]]
            if last_water_day is None:
                days_since = day - 1  # From day 1 to current day
            else:
                days_since = day - last_water_day - 1  # Days after last watering
            
            if last_water_day is None:
                # Never watered: check if first_due day has passed
                next_due_day = zone["first_due"]
            else:
                next_due_day = last_water_day + zone["interval"]
            
            if day >= next_due_day:
                # Calculate run time
                base_minutes = math.ceil(zone["minutes"] * percent / 100)
                
                # Calculate rain reduction
                rain_reduction = 0
                if not zone["covered"]:
                    if last_water_day is None:
                        # Rain from day 1 to current day
                        rain_reduction = sum(rain[0:day]) * minutes_per_mm
                    else:
                        # Rain from day after last watering to current day
                        rain_reduction = sum(rain[last_water_day:day]) * minutes_per_mm
                
                run_time = max(0, base_minutes - rain_reduction)
                
                # Determine which day this zone has been due since
                if last_water_day is None:
                    due_since = zone["first_due"]
                else:
                    due_since = last_water_day + zone["interval"]
                
                due_zones.append({
                    "name": zone["name"],
                    "due_since": due_since,
                    "run_time": run_time,
                    "flow": zone["flow"],
                    "original_index": zones.index(zone),
                    "zone_obj": zone
                })
        
        # Sort due zones
        due_zones.sort(key=lambda z: (z["due_since"], -z["run_time"], z["original_index"]))
        
        # Process each due zone
        current_time = open_time
        active_zones = []  # List of (start, end, flow) for zones running today
        
        for due_zone in due_zones:
            zone_name = due_zone["name"]
            run_time = due_zone["run_time"]
            flow = due_zone["flow"]
            
            # Check if zone should be skipped
            if run_time < min_run:
                skipped.append(zone_name)
                last_watered[zone_name] = day
                continue
            
            # Try to place the zone
            # Find earliest start time
            earliest_start = current_time
            
            # Check if we can fit this zone
            placed = False
            test_start = earliest_start
            
            while test_start + run_time <= close_time:
                test_end = test_start + run_time
                
                # Check zone count and flow at all minutes during the run
                can_place = True
                
                # Check if adding this zone violates constraints
                for minute in range(test_start, test_end):
                    zones_at_minute = sum(1 for s, e, _ in active_zones if s <= minute < e) + 1
                    flow_at_minute = sum(f for s, e, f in active_zones if s <= minute < e) + flow
                    
                    if zones_at_minute > max_zones or flow_at_minute > max_flow:
                        can_place = False
                        break
                
                if can_place:
                    runs.append({
                        "zone": zone_name,
                        "start": test_start,
                        "end": test_end
                    })
                    active_zones.append((test_start, test_end, flow))
                    last_watered[zone_name] = day
                    current_time = test_end
                    placed = True
                    break
                
                test_start += 1
            
            if not placed:
                put_off.append(zone_name)
        
        result.append({
            "day": day,
            "status": day_status,
            "runs": runs,
            "skipped": [zone["name"] for zone in zones if zone["name"] in skipped],
            "put_off": put_off
        })
    
    return result
