import math

def solve(data):
    rain = data["rain"]
    off_days = set(data["off_days"])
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
    
    num_days = len(rain)
    
    # Determine day statuses
    day_status = {}
    delay_remaining = 0
    
    for d in range(1, num_days + 1):
        if d in off_days:
            day_status[d] = 'off'
        elif rain[d-1] >= rain_limit:
            day_status[d] = 'rain'
            delay_remaining = rain_delay
        elif delay_remaining > 0:
            day_status[d] = 'rain'
            delay_remaining -= 1
        else:
            day_status[d] = 'open'
    
    last_watered = [None] * len(zones)
    due_since = [z["first_due"] for z in zones]
    
    def can_place(scheduled, start, rt, zone_flow):
        """Check if zone with given flow can run [start, start+rt) without violating constraints."""
        end = start + rt
        # Check at each "event point" within [start, end)
        events = {start}
        for (s, e, f) in scheduled:
            if s < end and e > start:
                if start < s < end:
                    events.add(s)
                if start < e < end:
                    events.add(e)
        
        for t in sorted(events):
            cnt = 1
            flow = zone_flow
            for (s, e, f) in scheduled:
                if s <= t < e:
                    cnt += 1
                    flow += f
            if cnt > max_zones_count or flow > max_flow:
                return False
        return True
    
    def find_start(scheduled, min_start, rt, zone_flow):
        """Find the earliest valid start time >= min_start."""
        candidates = {min_start}
        for (s, e, f) in scheduled:
            if e > min_start:
                candidates.add(e)
            if s > min_start:
                candidates.add(s)
        
        for start in sorted(candidates):
            if start + rt > close_time:
                break
            if can_place(scheduled, start, rt, zone_flow):
                return start
        
        return None
    
    result = []
    
    for d in range(1, num_days + 1):
        status = day_status[d]
        
        if status != 'open':
            result.append({
                "day": d, "status": status,
                "runs": [], "skipped": [], "put_off": []
            })
            continue
        
        # Gather due zones
        due_zones = []
        for i, z in enumerate(zones):
            if due_since[i] <= d:
                rt = math.ceil(percent * z["minutes"] / 100)
                if not z["covered"]:
                    if last_watered[i] is None:
                        rain_since = sum(rain[0:d])
                    else:
                        rain_since = sum(rain[last_watered[i]:d])
                    rt = rt - minutes_per_mm * rain_since
                due_zones.append((i, due_since[i], rt))
        
        # Sort: earliest due first, longer run first, then zone order
        due_zones.sort(key=lambda x: (x[1], -x[2], x[0]))
        
        runs = []
        skipped_indices = []
        put_off_names = []
        scheduled = []
        current_min_start = open_time
        
        for (i, ds, rt) in due_zones:
            z = zones[i]
            
            if rt < min_run:
                skipped_indices.append(i)
                last_watered[i] = d
                due_since[i] = d + z["interval"]
                continue
            
            start = find_start(scheduled, current_min_start, rt, z["flow"])
            
            if start is not None:
                end = start + rt
                scheduled.append((start, end, z["flow"]))
                runs.append({"zone": z["name"], "start": start, "end": end})
                current_min_start = max(current_min_start, start)
                last_watered[i] = d
                due_since[i] = d + z["interval"]
            else:
                put_off_names.append(z["name"])
        
        # Skipped names in zone order
        skipped_names = [zones[i]["name"] for i in sorted(skipped_indices)]
        
        result.append({
            "day": d,
            "status": status,
            "runs": runs,
            "skipped": skipped_names,
            "put_off": put_off_names
        })
    
    return result
