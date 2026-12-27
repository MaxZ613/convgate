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
    
    # Determine which days are rain-blocked
    # Rain day: rain >= rain_limit; blocks itself + next rain_delay non-off days
    # If another rain day occurs during delay, it resets the delay
    blocked = [False] * (num_days + 1)  # 1-indexed
    delay_remaining = 0
    
    for d in range(1, num_days + 1):
        if rain[d-1] >= rain_limit:
            blocked[d] = True
            delay_remaining = rain_delay
        elif d not in off_days and delay_remaining > 0:
            blocked[d] = True
            delay_remaining -= 1
        # off days pass through without consuming delay
    
    # Determine status of each day
    day_status = []
    for d in range(1, num_days + 1):
        if d in off_days:
            day_status.append("off")
        elif blocked[d]:
            day_status.append("rain")
        else:
            day_status.append("open")
    
    n_zones = len(zones)
    zone_last_watered = [None] * n_zones  # last day watered, None if never
    zone_due_since = [zones[i]["first_due"] for i in range(n_zones)]
    
    results = []
    
    for d in range(1, num_days + 1):
        status = day_status[d - 1]
        
        if status != "open":
            results.append({
                "day": d, "status": status,
                "runs": [], "skipped": [], "put_off": []
            })
            continue
        
        # Find zones that are due (due_since <= d)
        due_indices = [zi for zi in range(n_zones) if zone_due_since[zi] <= d]
        
        # Compute run times
        def calc_runtime(zi):
            z = zones[zi]
            rt = math.ceil(percent * z["minutes"] / 100)
            if not z["covered"]:
                last = zone_last_watered[zi]
                if last is None:
                    rain_mm = sum(rain[0:d])  # days 1 to d inclusive
                else:
                    rain_mm = sum(rain[last:d])  # days last+1 to d inclusive
                rt -= minutes_per_mm * rain_mm
            return rt
        
        runtimes = {zi: calc_runtime(zi) for zi in due_indices}
        
        # Sort: earliest due first, then longer run first, then zone order
        due_indices.sort(key=lambda zi: (zone_due_since[zi], -runtimes[zi], zi))
        
        scheduled = []  # (start, end, flow) of placed zones
        runs = []       # (zi, start, end)
        skipped_set = set()
        put_off_list = []
        
        for zi in due_indices:
            rt = runtimes[zi]
            
            if rt < min_run:
                skipped_set.add(zi)
                continue
            
            flow = zones[zi]["flow"]
            
            # Gather candidate start times: open_time and start/end of scheduled zones
            candidate_set = {open_time}
            for s, e, f in scheduled:
                candidate_set.add(s)
                candidate_set.add(e)
            candidates = sorted(c for c in candidate_set if c >= open_time)
            
            def can_place(cand, _rt=rt, _flow=flow):
                """Check if zone can start at cand."""
                if cand + _rt > close_time:
                    return False
                # Find all sub-interval boundaries within [cand, cand+_rt)
                events = {cand}
                for s, e, f in scheduled:
                    if cand < s < cand + _rt:
                        events.add(s)
                    if cand < e < cand + _rt:
                        events.add(e)
                # At each boundary, check constraints
                for t in sorted(events):
                    count = sum(1 for s, e, f in scheduled if s <= t < e)
                    total_flow = sum(f for s, e, f in scheduled if s <= t < e)
                    if count >= max_zones or total_flow + _flow > max_flow:
                        return False
                return True
            
            placed = False
            for cand in candidates:
                if cand + rt > close_time:
                    break
                if can_place(cand):
                    scheduled.append((cand, cand + rt, flow))
                    runs.append((zi, cand, cand + rt))
                    placed = True
                    break
            
            if not placed:
                put_off_list.append(zi)
        
        # Update zone states for watered zones (ran or skipped)
        for zi, s, e in runs:
            zone_last_watered[zi] = d
            zone_due_since[zi] = d + zones[zi]["interval"]
        for zi in skipped_set:
            zone_last_watered[zi] = d
            zone_due_since[zi] = d + zones[zi]["interval"]
        # put_off zones: no change (stays due)
        
        # Build output in required format
        skipped_ordered = [zones[zi]["name"] for zi in range(n_zones) if zi in skipped_set]
        runs_out = [{"zone": zones[zi]["name"], "start": s, "end": e} for zi, s, e in runs]
        put_off_names = [zones[zi]["name"] for zi in put_off_list]
        
        results.append({
            "day": d,
            "status": status,
            "runs": runs_out,
            "skipped": skipped_ordered,
            "put_off": put_off_names
        })
    
    return results
