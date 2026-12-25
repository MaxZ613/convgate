import json
from math import ceil

def solve(data):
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
    num_zones = len(zones)
    
    # Track last watering day for each zone (0 means never watered)
    last_watered = [0] * num_zones
    
    # Track rain delay until day
    rain_delay_until = 0
    
    result = []
    
    for day in range(1, num_days + 1):
        if day in off_days and day <= rain_delay_until:
            rain_delay_until += 1
        day_result = {
            "day": day,
            "status": "",
            "runs": [],
            "skipped": [],
            "put_off": []
        }
        
        # Check if off day
        if day in off_days:
            if rain[day - 1] >= rain_limit:
                rain_delay_until = day + rain_delay
            day_result["status"] = "off"
            result.append(day_result)
            continue
        
        # Check rain delay and rain days
        current_rain = rain[day - 1]
        
        if rain_delay_until >= day and current_rain < rain_limit:
            day_result["status"] = "rain"
            result.append(day_result)
            continue
        
        if current_rain >= rain_limit:
            day_result["status"] = "rain"
            rain_delay_until = day + rain_delay
            result.append(day_result)
            continue
        
        # This is an open day
        day_result["status"] = "open"
        
        # Calculate run times for all zones
        due_zones = []
        for zone_idx, zone in enumerate(zones):
            # Check if zone is due
            if last_watered[zone_idx] == 0:
                # Never watered, check if first_due <= day
                is_due = zone["first_due"] <= day
                days_since = day - 0 if is_due else None
            else:
                # Check if interval has passed
                days_since_watered = day - last_watered[zone_idx]
                is_due = days_since_watered >= zone["interval"]
                days_since = last_watered[zone_idx] if is_due else None
            
            if not is_due:
                continue
            
            # Calculate run time
            base_minutes = ceil(zone["minutes"] * percent / 100)
            
            # Calculate rain reduction
            rain_reduction = 0
            if not zone["covered"]:
                rain_since_start = last_watered[zone_idx]
                for rain_day in range(rain_since_start + 1, day + 1):
                    rain_reduction += rain[rain_day - 1] * minutes_per_mm
            
            run_time = base_minutes - rain_reduction
            
            if run_time < min_run:
                # Zone is skipped
                day_result["skipped"].append(zone["name"])
                last_watered[zone_idx] = day
                continue
            
            due_zones.append({
                "index": zone_idx,
                "name": zone["name"],
                "run_time": run_time,
                "flow": zone["flow"],
                "first_due": zone["first_due"],
                "last_watered": last_watered[zone_idx] + zone["interval"] if last_watered[zone_idx] else zone["first_due"]
            })
        
        # Sort due zones
        due_zones.sort(key=lambda z: (z["last_watered"], -z["run_time"], z["index"]))
        
        # Place zones
        current_time = open_time
        active_zones = []  # List of (start, end, flow) tuples
        
        for due_zone in due_zones:
            zone_idx = due_zone["index"]
            run_time = due_zone["run_time"]
            flow = due_zone["flow"]
            
            # Find earliest start time
            start_time = current_time
            end_time = start_time + run_time
            
            # Check constraints
            can_place = False
            while start_time < close_time:
                end_time = start_time + run_time
                
                if end_time > close_time:
                    break
                
                # Count zones and flow at this time
                overlapping = [z for z in active_zones if z[0] < end_time and start_time < z[1]]
                zone_count = len(overlapping) + 1
                total_flow = sum(z[2] for z in overlapping) + flow
                
                if zone_count <= max_zones and total_flow <= max_flow:
                    can_place = True
                    break
                
                # Try next possible start time
                if overlapping:
                    start_time = max(z[1] for z in overlapping)
                else:
                    start_time += 1
            
            if can_place:
                day_result["runs"].append({
                    "zone": due_zone["name"],
                    "start": start_time,
                    "end": end_time
                })
                active_zones.append((start_time, end_time, flow))
                last_watered[zone_idx] = day
                current_time = start_time
            else:
                day_result["put_off"].append(due_zone["name"])
        
        result.append(day_result)
    
    return result
