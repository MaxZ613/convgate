def solve(data):
    readings = data["readings"]
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]
    
    # Step 1: For each time, keep the reading with highest received (first in list wins ties)
    best = {}  # time -> (received, index, reading)
    for i, r in enumerate(readings):
        t = r["time"]
        if t not in best:
            best[t] = (r["received"], i, r)
        else:
            existing = best[t]
            if r["received"] > existing[0]:
                best[t] = (r["received"], i, r)
            # if equal received, first in list wins (lower index), so don't update
    
    selected = [v[2] for v in best.values()]
    
    # Step 2: Remove suspect readings
    selected = [r for r in selected if not r["suspect"]]
    
    # Step 3: Assign readings to intervals
    # Interval i (0-indexed): covers (start + i*width, start + (i+1)*width]
    # label = start + (i+1)*width
    
    intervals_readings = [[] for _ in range(count)]
    
    for r in selected:
        t = r["time"]
        # Which interval? t in (start + i*width, start + (i+1)*width]
        # t > start + i*width and t <= start + (i+1)*width
        # i < (t - start) / width and i >= (t - start - 1) / width ... 
        # Actually: t <= start + (i+1)*width => i >= (t-start)/width - 1
        # and t > start + i*width => i < (t-start)/width
        # So i = ceil((t-start)/width) - 1, but need to be careful
        if t <= start:
            continue
        offset = t - start  # offset > 0
        # i+1 = ceil(offset / width)
        import math
        interval_idx = math.ceil(offset / width) - 1
        if interval_idx < 0 or interval_idx >= count:
            continue
        intervals_readings[interval_idx].append(r["value"])
    
    # Step 4: Compute median for each interval
    def median(vals):
        s = sorted(vals)
        n = len(s)
        if n == 0:
            return None
        # With even number, lower of two middle values
        # middle index (0-based): (n-1)//2 for lower middle
        return s[(n - 1) // 2]
    
    # Compute raw values (None if no readings)
    raw_values = []
    for i in range(count):
        if intervals_readings[i]:
            raw_values.append(median(intervals_readings[i]))
        else:
            raw_values.append(None)
    
    # Step 5: Fill intervals
    final_values = list(raw_values)
    fill_count = 0
    for i in range(count):
        if raw_values[i] is not None:
            fill_count = 0
            # has value, no fill needed
        else:
            # Try to fill from previous interval with value
            if i == 0:
                fill_count = 0  # no previous
                final_values[i] = None
            else:
                # Check if previous final value came from actual readings or fill
                # We fill if previous had a value (actual or filled) and fill_count < max_fill
                if final_values[i-1] is not None and fill_count < max_fill:
                    final_values[i] = final_values[i-1]
                    fill_count += 1
                else:
                    final_values[i] = None
                    fill_count = 0  # reset since we can't fill
    
    # Step 6: Compute alarm
    alarm_state = False
    alarms = []
    for i in range(count):
        v = final_values[i]
        if v is not None:
            if not alarm_state and v >= alarm_on:
                alarm_state = True
            elif alarm_state and v < alarm_off:
                alarm_state = False
        alarms.append(alarm_state)
    
    # Step 7: Summary percentile
    # Only actual readings (not filled, not null)
    summary_values = sorted([raw_values[i] for i in range(count) if raw_values[i] is not None])
    n = len(summary_values)
    if n == 0:
        summary = None
    else:
        import math
        pos = math.ceil(percentile * n / 100)
        pos = max(1, min(pos, n))
        summary = summary_values[pos - 1]
    
    # Build output
    intervals_out = []
    for i in range(count):
        label = start + (i + 1) * width
        num_readings = len(intervals_readings[i])
        v = final_values[i]
        intervals_out.append({
            "label": label,
            "readings": num_readings,
            "value": v,
            "alarm": alarms[i]
        })
    
    return {"intervals": intervals_out, "summary": summary}
