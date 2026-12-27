import math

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
    
    # Determine day statuses
    rain_days = set()
    for d in range(1, num_days + 1):
        if rain[d-1] >= rain_limit:
            rain_days.add(d)
    
    day_status = {}
    delay_remaining = 0
    
    for d in range(1, num_days + 1):
        if d in off_days_set:
            day_status[d] = 'off'
        elif d in rain_days:
            day_status[d] = 'rain'
            delay_remaining = rain_delay
        elif delay_remaining > 0:
            day_status[d] = 'rain'
            delay_remaining -= 1
        else:
            day_status[d] = 'open'
    
    # Zone state: last_watered=0 means "never watered" (before day 1)
    zone_index = {z['name']: i for i, z in enumerate(zones)}
    zone_due_since = {z['name']: z['first_due'] for z in zones}
    zone_last_watered = {z['name']: 0 for z in zones}
    
    result = []
    
    for d in range(1, num_days + 1):
        status = day_status[d]
        
        if status != 'open':
            result.append({"day": d, "status": status, "runs": [], "skipped": [], "put_off": []})
            continue
        
        def calc_runtime(z, day=d):
            base = math.ceil(z['minutes'] * percent / 100)
            if not z['covered']:
                last = zone_last_watered[z['name']]
                r = sum(rain[last:day])
                base -= minutes_per_mm * r
            return base
        
        # Find due zones (due_since <= d)
        due_zones = [z for z in zones if zone_due_since[z['name']] <= d]
        
        # Sort by: earliest due_since, then longer runtime (desc), then original order
        due_zones.sort(key=lambda z: (
            zone_due_since[z['name']],
            -calc_runtime(z),
            zone_index[z['name']]
        ))
        
        placed = []  # list of (start, end, flow)
        runs = []
        skipped_set = set()
        put_off = []
        
        for z in due_zones:
            name = z['name']
            runtime = calc_runtime(z)
            
            if runtime < min_run:
                skipped_set.add(name)
                zone_last_watered[name] = d
                zone_due_since[name] = d + z['interval']
                continue
            
            # Candidate start times
            candidate_starts = sorted(set([open_time] + [p[1] for p in placed]))
            
            chosen_start = None
            for cand in candidate_starts:
                end_time = cand + runtime
                if end_time > close_time:
                    break
                
                # Check at all critical time points in [cand, end_time)
                crits = {cand}
                for p in placed:
                    if cand < p[0] < end_time:
                        crits.add(p[0])
                    if cand < p[1] < end_time:
                        crits.add(p[1])
                
                ok = True
                for t in sorted(crits):
                    zc = 1
                    fc = z['flow']
                    for p in placed:
                        if p[0] <= t < p[1]:
                            zc += 1
                            fc += p[2]
                    if zc > max_zones or fc > max_flow:
                        ok = False
                        break
                
                if ok:
                    chosen_start = cand
                    break
            
            if chosen_start is None:
                put_off.append(name)
                continue
            
            end_time = chosen_start + runtime
            placed.append((chosen_start, end_time, z['flow']))
            runs.append({"zone": name, "start": chosen_start, "end": end_time})
            zone_last_watered[name] = d
            zone_due_since[name] = d + z['interval']
        
        skipped_ordered = [z['name'] for z in zones if z['name'] in skipped_set]
        
        result.append({
            "day": d,
            "status": status,
            "runs": runs,
            "skipped": skipped_ordered,
            "put_off": put_off
        })
    
    return result
