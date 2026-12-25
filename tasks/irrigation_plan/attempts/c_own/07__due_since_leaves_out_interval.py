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
    
    # Track last watering day for each zone (0 means never watered)
    last_watered = {zone["name"]: 0 for zone in zones}
    
    # Track rain delay
    rain_delay_until = 0
    
    result = []
    
    for day in range(1, num_days + 1):
        if day in off_days and day <= rain_delay_until:
            rain_delay_until += 1
        day_rain = rain[day - 1]
        
        # Determine day status
        is_off_day = day in off_days
        is_rain_day = day_rain >= rain_limit
        
        # Update rain delay
        if is_rain_day:
            rain_delay_until = day + rain_delay
        
        is_delayed = day <= rain_delay_until and not is_off_day
        
        status = "off" if is_off_day else ("rain" if (is_rain_day or is_delayed) else "open")
        
        day_entry = {
            "day": day,
            "status": status,
            "runs": [],
            "skipped": [],
            "put_off": []
        }
        
        if status != "open":
            result.append(day_entry)
            continue
        
        # Find due zones
        due_zones = []
        for zone in zones:
            last_water_day = last_watered[zone["name"]]
            if last_water_day == 0:
                # Never watered
                is_due = day >= zone["first_due"]
            else:
                # Check if interval has passed
                is_due = day >= last_water_day + zone["interval"]
            
            if is_due:
                due_zones.append(zone)
        
        # Calculate run times and filter
        zone_runs = []
        for zone in due_zones:
            last_water_day = last_watered[zone["name"]]
            
            # Calculate run time
            run_minutes = ceil(zone["minutes"] * percent / 100)
            
            # Subtract rain effect if not covered
            if not zone["covered"]:
                rain_since = 0
                if last_water_day == 0:
                    # Rain from day 1 to current day
                    for d in range(1, day + 1):
                        rain_since += rain[d - 1]
                else:
                    # Rain from day after last watering to current day
                    for d in range(last_water_day + 1, day + 1):
                        rain_since += rain[d - 1]
                
                run_minutes -= rain_since * minutes_per_mm
            
            run_minutes = max(0, run_minutes)
            
            if run_minutes >= min_run:
                zone_runs.append({
                    "zone": zone,
                    "run_minutes": run_minutes,
                    "last_due_day": last_water_day if last_water_day > 0 else zone["first_due"]
                })
            else:
                day_entry["skipped"].append(zone["name"])
                last_watered[zone["name"]] = day
        
        # Sort: by earliest due day, then by longer run time, then by zone order
        zone_order = {zone["name"]: i for i, zone in enumerate(zones)}
        zone_runs.sort(key=lambda x: (
            x["last_due_day"] if x["zone"]["name"] in [z["name"] for z in due_zones] else float('inf'),
            -x["run_minutes"],
            zone_order[x["zone"]["name"]]
        ))
        
        # For proper sorting by due date
        zone_runs.sort(key=lambda x: (
            x["last_due_day"],
            -x["run_minutes"],
            zone_order[x["zone"]["name"]]
        ))
        
        # Schedule runs
        active_runs = []  # List of (end_time, flow)
        placed_zones = set()
        
        for item in zone_runs:
            zone = item["zone"]
            run_minutes = item["run_minutes"]
            
            # Find earliest start time
            start_time = open_time
            
            # Must not start before any existing run ends
            for run in day_entry["runs"]:
                start_time = max(start_time, run["start"])
            while True:
                running = [run for run in active_runs if run[0] > start_time]
                if len(running) < max_zones and sum(f for _, f in running) + zone["flow"] <= max_flow:
                    break
                start_time = min(e for e, _ in running)
            
            end_time = start_time + run_minutes
            
            # Check if ends after close
            if end_time > close_time:
                day_entry["put_off"].append(zone["name"])
                continue
            
            # Check constraints during the run
            valid = True
            for check_min in range(start_time, end_time):
                # Count active zones at this minute
                active_count = 1  # This zone
                active_flow = zone["flow"]
                
                for other_end, other_flow in active_runs:
                    if check_min < other_end:
                        active_count += 1
                        active_flow += other_flow
                
                if active_count > max_zones or active_flow > max_flow:
                    valid = False
                    break
            
            if not valid:
                day_entry["put_off"].append(zone["name"])
                continue
            
            # Place the zone
            day_entry["runs"].append({
                "zone": zone["name"],
                "start": start_time,
                "end": end_time
            })
            active_runs.append((end_time, zone["flow"]))
            last_watered[zone["name"]] = day
            placed_zones.add(zone["name"])
        
        result.append(day_entry)
    
    return result
