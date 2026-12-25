import json
from math import ceil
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
    
    # Track when each zone was last watered
    last_watered = {}
    for zone in zones:
        last_watered[zone["name"]] = 0  # Day 0 means never watered
    
    result = []
    rain_delay_until = 0  # Until which day watering is delayed due to rain
    
    for day in range(1, num_days + 1):
        if day in off_days and day <= rain_delay_until:
            rain_delay_until += 1
        # Determine day status
        if day in off_days:
            if rain[day - 1] >= rain_limit:
                rain_delay_until = day + rain_delay
            status = "off"
            result.append({"day": day, "status": status, "runs": [], "skipped": [], "put_off": []})
            continue
        
        # Check if it's a rain day
        if rain[day - 1] >= rain_limit:
            rain_delay_until = day + rain_delay
            status = "rain"
            result.append({"day": day, "status": status, "runs": [], "skipped": [], "put_off": []})
            continue
        
        # Check if we're in rain delay
        if day <= rain_delay_until:
            status = "rain"
            result.append({"day": day, "status": status, "runs": [], "skipped": [], "put_off": []})
            continue
        
        status = "open"
        
        # Calculate run times for due zones
        due_zones = []
        for zone in zones:
            if day >= zone["first_due"]:
                days_since_watering = day - last_watered[zone["name"]]
                days_since_interval_start = (day - last_watered[zone["name"]] - 1) % zone["interval"] + 1
                if zone["name"] in last_watered and days_since_interval_start == 1 or last_watered[zone["name"]] == 0:
                    if last_watered[zone["name"]] == 0 or (day - last_watered[zone["name"]]) % zone["interval"] == 0 or (day - last_watered[zone["name"]]) > zone["interval"]:
                        pass
        
        # Recalculate: zone is due if enough days have passed since last watering
        due_zones = []
        for zone in zones:
            last_day = last_watered[zone["name"]]
            if last_day == 0:  # Never watered
                if day >= zone["first_due"]:
                    due_zones.append(zone)
            else:
                if (day - last_day) >= zone["interval"]:
                    due_zones.append(zone)
        
        # Calculate run times
        runs_info = []
        for zone in due_zones:
            run_time = ceil(zone["minutes"] * percent / 100)
            
            if not zone["covered"]:
                last_day = last_watered[zone["name"]]
                if last_day == 0:
                    rain_since = sum(rain[0:day])
                else:
                    rain_since = sum(rain[last_day:day])
                run_time -= rain_since * minutes_per_mm
            
            runs_info.append({
                "zone": zone,
                "run_time": max(0, run_time),
                "first_due_day": last_watered[zone["name"]] if last_watered[zone["name"]] != 0 else zone["first_due"],
                "index": zones.index(zone)
            })
        
        # Sort: by first due day (earliest first), then by run time (longest first), then by zone order
        runs_info.sort(key=lambda x: (x["first_due_day"], -x["run_time"], x["index"]))
        
        # Place zones
        placed_runs = []
        skipped = []
        put_off = []
        active_zones = {}  # {zone_name: (start, end)}
        
        for info in runs_info:
            zone = info["zone"]
            run_time = info["run_time"]
            
            if run_time < min_run:
                skipped.append(zone["name"])
                last_watered[zone["name"]] = day
                continue
            
            # Find earliest start time
            start_time = open_time
            for placed_zone_name, (placed_start, placed_end) in active_zones.items():
                start_time = max(start_time, placed_start)
            while True:
                running = [(e, z["flow"]) for z in zones for n, (_, e) in active_zones.items() if n == z["name"] and e > start_time]
                if len(running) < max_zones and sum(f for _, f in running) + zone["flow"] <= max_flow:
                    break
                start_time = min(e for e, _ in running)
            
            # Try to place the zone
            end_time = start_time + run_time
            
            if end_time > close_time:
                put_off.append(zone["name"])
                continue
            
            # Check constraints during the run
            valid = True
            for minute in range(start_time, end_time):
                # Count active zones at this minute
                active_count = 1
                total_flow = zone["flow"]
                for other_name, (other_start, other_end) in active_zones.items():
                    if other_start <= minute < other_end:
                        active_count += 1
                        total_flow += next(z["flow"] for z in zones if z["name"] == other_name)
                
                if active_count > max_zones or total_flow > max_flow:
                    valid = False
                    break
            
            if valid:
                active_zones[zone["name"]] = (start_time, end_time)
                placed_runs.append({"zone": zone["name"], "start": start_time, "end": end_time})
                last_watered[zone["name"]] = day
            else:
                put_off.append(zone["name"])
        
        result.append({
            "day": day,
            "status": status,
            "runs": placed_runs,
            "skipped": [zone["name"] for zone in zones if zone["name"] in skipped],
            "put_off": put_off
        })
    
    return result
