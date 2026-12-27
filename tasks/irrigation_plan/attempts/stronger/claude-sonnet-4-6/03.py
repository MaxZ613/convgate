import math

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
    n_zones = len(zones)
    
    # Determine day status: 'off', 'rain', 'open'
    day_status = []
    delay_remaining = 0
    for d_idx in range(num_days):
        day = d_idx + 1
        if rain[d_idx] >= rain_limit:
            day_status.append('rain')
            delay_remaining = rain_delay
        elif day in off_days:
            day_status.append('off')
            # off days don't consume rain delay
        elif delay_remaining > 0:
            day_status.append('rain')
            delay_remaining -= 1
        else:
            day_status.append('open')
    
    zone_last_watered = [None] * n_zones  # 1-indexed day or None
    zone_next_due = [zones[i]["first_due"] for i in range(n_zones)]
    
    result = []
    
    for d_idx in range(num_days):
        day = d_idx + 1
        status = day_status[d_idx]
        
        if status != 'open':
            result.append({
                "day": day, "status": status,
                "runs": [], "skipped": [], "put_off": []
            })
            continue
        
        # Due zones in zone order
        due = [i for i in range(n_zones) if zone_next_due[i] <= day]
        
        # Compute run times
        run_times = {}
        for i in due:
            z = zones[i]
            rt = math.ceil(z["minutes"] * percent / 100)
            if not z["covered"]:
                last = zone_last_watered[i]
                # Rain from day after last watered (or day 1) to current day
                r_start = 0 if last is None else last  # last is 1-indexed day, so index = last
                rain_mm = sum(rain[r] for r in range(r_start, d_idx + 1))
                rt -= minutes_per_mm * rain_mm
            run_times[i] = rt
        
        skipped = [i for i in due if run_times[i] < min_run]
        to_place = [i for i in due if run_times[i] >= min_run]
        
        # Sort: earliest due day first, then longer runtime first, then zone order
        to_place.sort(key=lambda i: (zone_next_due[i], -run_times[i], i))
        
        runs = []
        put_off = []
        placed = []  # (start, end, flow)
        min_start = open_time
        
        for i in to_place:
            z = zones[i]
            rt = run_times[i]
            flow = z["flow"]
            start = min_start
            
            while True:
                end = start + rt
                if end > close_time:
                    put_off.append(i)
                    break
                
                # Collect event points in [start, end) where zone count or flow might change
                events = {start}
                for ps, pe, pf in placed:
                    if ps < end and pe > start:
                        if start < ps < end:
                            events.add(ps)
                        if start < pe < end:
                            events.add(pe)
                
                valid = True
                next_start = None
                
                for t in sorted(events):
                    cnt = 1  # the new zone
                    fl = flow
                    earliest_end = None
                    for ps, pe, pf in placed:
                        if ps <= t < pe:
                            cnt += 1
                            fl += pf
                            if earliest_end is None or pe < earliest_end:
                                earliest_end = pe
                    if cnt > max_zones or fl > max_flow:
                        valid = False
                        next_start = earliest_end
                        break
                
                if valid:
                    placed.append((start, end, flow))
                    runs.append({"zone": z["name"], "start": start, "end": end})
                    min_start = start
                    break
                else:
                    start = next_start
        
        # Update states for skipped zones (counts as watered)
        for i in skipped:
            zone_last_watered[i] = day
            zone_next_due[i] = day + zones[i]["interval"]
        
        # Update states for zones that ran
        placed_set = {r["zone"] for r in runs}
        for i in range(n_zones):
            if zones[i]["name"] in placed_set:
                zone_last_watered[i] = day
                zone_next_due[i] = day + zones[i]["interval"]
        
        result.append({
            "day": day,
            "status": "open",
            "runs": runs,
            "skipped": [zones[i]["name"] for i in skipped],
            "put_off": [zones[i]["name"] for i in put_off]
        })
    
    return result
