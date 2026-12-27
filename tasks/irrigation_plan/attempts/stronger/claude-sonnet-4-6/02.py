import math

def solve(data):
    rain = data["rain"]
    off_days_set = set(data["off_days"])
    rain_limit = data["rain_limit"]
    rain_delay = data["rain_delay"]
    open_time = data["open"]
    close_time = data["close"]
    max_zones_count = data["max_zones"]
    max_flow = data["max_flow"]
    percent = data["percent"]
    minutes_per_mm = data["minutes_per_mm"]
    min_run = data["min_run"]
    zones = data["zones"]
    n = len(zones)
    num_days = len(rain)
    
    # Determine status of each day
    day_status = [None] * (num_days + 1)  # 1-indexed
    delay_remaining = 0
    
    for d in range(1, num_days + 1):
        r = rain[d - 1]
        is_off = d in off_days_set
        is_rain_day = r >= rain_limit
        
        if is_off:
            day_status[d] = 'off'
            # off days don't count toward delay countdown
        elif is_rain_day:
            day_status[d] = 'rain'
            delay_remaining = rain_delay
        elif delay_remaining > 0:
            day_status[d] = 'rain'
            delay_remaining -= 1
        else:
            day_status[d] = 'open'
    
    # Zone state (1-indexed days)
    last_watered = [None] * n  # day last watered/skipped
    next_due = [zones[i]["first_due"] for i in range(n)]
    due_since = [None] * n  # day zone first became due (current cycle)
    
    result = []
    
    for d in range(1, num_days + 1):
        st = day_status[d]
        
        # Update due_since for newly due zones
        for i in range(n):
            if due_since[i] is None and next_due[i] <= d:
                due_since[i] = next_due[i]
        
        if st != 'open':
            result.append({"day": d, "status": st, "runs": [], "skipped": [], "put_off": []})
            continue
        
        # Find all due zones
        due_indices = [i for i in range(n) if next_due[i] <= d]
        
        # Calculate run time for each due zone
        runtimes = {}
        for i in due_indices:
            z = zones[i]
            base = math.ceil(z["minutes"] * percent / 100)
            if not z["covered"]:
                lw = last_watered[i]
                if lw is None:
                    rain_mm = sum(rain[0:d])  # days 1..d
                else:
                    rain_mm = sum(rain[lw:d])  # days lw+1..d
                base -= minutes_per_mm * rain_mm
            runtimes[i] = base
        
        # Separate skipped and to-place
        skipped_set = set(i for i in due_indices if runtimes[i] < min_run)
        to_place = [i for i in due_indices if i not in skipped_set]
        
        # Sort: earliest due_since, longer runtime, original order
        to_place.sort(key=lambda i: (due_since[i], -runtimes[i], i))
        
        placed = []  # (start, end, flow) of placed zones
        runs = []    # (zone_idx, start, end) in placement order
        put_off_list = []
        current_min_start = open_time
        
        for i in to_place:
            rt = runtimes[i]
            flow = zones[i]["flow"]
            start = current_min_start
            
            while True:
                end = start + rt
                if end > close_time:
                    put_off_list.append(i)
                    break
                
                # Collect critical time points in [start, end)
                event_points = {start}
                for s, e, f in placed:
                    if s < end and e > start:  # overlaps our interval
                        if s > start:
                            event_points.add(s)
                        if start < e < end:
                            event_points.add(e)
                
                ok = True
                next_start = None
                
                for t in sorted(event_points):
                    # Count zones running at time t (including new zone)
                    cnt = 1
                    fl = flow
                    min_end = None
                    for s, e, f in placed:
                        if s <= t < e:
                            cnt += 1
                            fl += f
                            if min_end is None or e < min_end:
                                min_end = e
                    
                    if cnt > max_zones_count or fl > max_flow:
                        ok = False
                        next_start = min_end
                        break
                
                if ok:
                    placed.append((start, end, flow))
                    runs.append((i, start, end))
                    current_min_start = start
                    break
                else:
                    if next_start is None or next_start <= start:
                        # Safety fallback
                        put_off_list.append(i)
                        break
                    start = next_start
        
        # Update zone state
        watered_today = set()
        for i, s, e in runs:
            watered_today.add(i)
        for i in skipped_set:
            watered_today.add(i)
        
        for i in watered_today:
            last_watered[i] = d
            next_due[i] = d + zones[i]["interval"]
            due_since[i] = None
        
        result.append({
            "day": d,
            "status": "open",
            "runs": [{"zone": zones[i]["name"], "start": s, "end": e} for i, s, e in runs],
            "skipped": [zones[i]["name"] for i in range(n) if i in skipped_set],
            "put_off": [zones[i]["name"] for i in put_off_list]
        })
    
    return result
