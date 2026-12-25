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
    zone_index = {zone["name"]: i for i, zone in enumerate(zones)}
    
    # Track when each zone was last watered (None if never)
    last_watered = [None] * len(zones)
    # Track which day each zone is due
    next_due = [zone["first_due"] for zone in zones]
    # Track rain delay end day
    rain_delay_until = 0
    
    result = []
    
    for day in range(1, num_days + 1):
        if day in off_days and day <= rain_delay_until:
            rain_delay_until += 1
        day_rain = rain[day - 1]
        
        # Determine day status
        if day in off_days:
            if rain[day - 1] >= rain_limit:
                rain_delay_until = day + rain_delay
            status = "off"
            result.append({
                "day": day,
                "status": status,
                "runs": [],
                "skipped": [],
                "put_off": []
            })
            continue
        
        # Check if it's a rain day
        if day_rain >= rain_limit:
            rain_delay_until = day + rain_delay
            status = "rain"
            result.append({
                "day": day,
                "status": status,
                "runs": [],
                "skipped": [],
                "put_off": []
            })
            continue
        
        # Check if still in rain delay
        if day <= rain_delay_until:
            status = "rain"
            result.append({
                "day": day,
                "status": status,
                "runs": [],
                "skipped": [],
                "put_off": []
            })
            continue
        
        # It's an open day
        status = "open"
        
        # Find due zones
        due_zones = []
        for i, zone in enumerate(zones):
            if next_due[i] <= day:
                due_zones.append(i)
        
        # Calculate run times and filter
        zone_run_times = {}
        skipped = []
        
        for zone_idx in due_zones:
            zone = zones[zone_idx]
            run_time = ceil(zone["minutes"] * percent / 100)
            
            # Subtract rain effect if not covered
            if not zone["covered"]:
                rain_since_last = 0
                if last_watered[zone_idx] is None:
                    # Rain from day 1 to current day
                    rain_since_last = sum(rain[0:day])
                else:
                    # Rain from day after last watering to current day
                    rain_since_last = sum(rain[last_watered[zone_idx]:day])
                run_time -= rain_since_last * minutes_per_mm
            
            if run_time < min_run:
                skipped.append(zone["name"])
                last_watered[zone_idx] = day
                next_due[zone_idx] = day + zone["interval"]
            else:
                zone_run_times[zone_idx] = run_time
        
        # Sort remaining zones: by earliest due day, then by longest run time, then by order
        active_zones = sorted(
            zone_run_times.keys(),
            key=lambda i: (next_due[i], -zone_run_times[i], i)
        )
        
        # Schedule zones
        runs = []
        put_off = []
        current_time = open_time
        active_on_day = []  # List of (zone_idx, start, end)
        
        for zone_idx in active_zones:
            run_time = zone_run_times[zone_idx]
            zone = zones[zone_idx]
            
            # Find earliest start time
            start = current_time
            
            # Check constraint: at no time more than max_zones running
            # Check constraint: at no time drawing more than max_flow
            placed = False
            
            for attempt_start in range(start, close_time):
                attempt_end = attempt_start + run_time
                
                if attempt_end > close_time:
                    break
                
                # Check max_zones constraint
                overlapping = sum(1 for _, s, e in active_on_day if not (attempt_end <= s or attempt_start >= e))
                if overlapping + 1 > max_zones:
                    continue
                
                # Check max_flow constraint
                overlapping_flow = sum(zones[idx]["flow"] for idx, s, e in active_on_day if not (attempt_end <= s or attempt_start >= e))
                if overlapping_flow + zone["flow"] > max_flow:
                    continue
                
                # Can place here
                start = attempt_start
                placed = True
                break
            
            if placed:
                end = start + run_time
                runs.append({"zone": zone["name"], "start": start, "end": end})
                active_on_day.append((zone_idx, start, end))
                current_time = end
                last_watered[zone_idx] = day
                next_due[zone_idx] = day + zone["interval"]
            else:
                put_off.append(zone["name"])
        
        result.append({
            "day": day,
            "status": status,
            "runs": runs,
            "skipped": skipped,
            "put_off": put_off
        })
    
    return result
