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
            # if equal received, keep the one with lower index (first in list)
    
    selected = [v[2] for v in best.values()]
    
    # Step 2: Remove suspect readings
    selected = [r for r in selected if not r["suspect"]]
    
    # Step 3: Assign readings to intervals
    # Interval i (0-indexed) covers (start + i*width, start + (i+1)*width]
    # label = start + (i+1)*width
    intervals_readings = [[] for _ in range(count)]
    
    for r in selected:
        t = r["time"]
        # Which interval? t in (start + i*width, start + (i+1)*width]
        # t > start + i*width and t <= start + (i+1)*width
        # i < (t - start) / width and i >= (t - start - 1) / width ... 
        # Actually: i = ceil((t - start) / width) - 1
        if t <= start:
            continue
        offset = t - start  # offset > 0
        # interval index: (offset - 1) // width
        idx = (offset - 1) // width
        if 0 <= idx < count:
            intervals_readings[idx].append(r["value"])
    
    # Step 4: Compute medians
    def median(vals):
        s = sorted(vals)
        n = len(s)
        if n == 0:
            return None
        # With even number, lower of two middle values
        # middle index (lower): (n-1)//2
        return s[(n - 1) // 2]
    
    interval_values = []
    for vals in intervals_readings:
        if vals:
            interval_values.append(median(vals))
        else:
            interval_values.append(None)
    
    # Step 5: Fill empty intervals
    # At most max_fill consecutive filled intervals
    final_values = list(interval_values)
    fill_count = 0
    last_value = None
    has_had_reading = False
    
    for i in range(count):
        if interval_values[i] is not None:
            final_values[i] = interval_values[i]
            last_value = interval_values[i]
            has_had_reading = True
            fill_count = 0
        else:
            if has_had_reading and fill_count < max_fill:
                final_values[i] = last_value
                fill_count += 1
            else:
                final_values[i] = None
    
    # Step 6: Alarm state
    alarm_states = []
    alarm = False
    for i in range(count):
        v = final_values[i]
        if v is not None:
            if not alarm and v >= alarm_on:
                alarm = True
            elif alarm and v < alarm_off:
                alarm = False
        alarm_states.append(alarm)
    
    # Step 7: Summary percentile
    # Only intervals with actual readings (not filled, not null)
    summary_values = []
    for i in range(count):
        if intervals_readings[i]:  # has real readings
            summary_values.append(interval_values[i])
    
    if not summary_values:
        summary = None
    else:
        s = sorted(summary_values)
        n = len(s)
        import math
        pos = math.ceil(percentile * n / 100)
        pos = max(1, min(pos, n))
        summary = s[pos - 1]
    
    # Build output
    intervals_out = []
    for i in range(count):
        label = start + (i + 1) * width
        num_readings = len(intervals_readings[i])
        value = final_values[i]
        alarm_state = alarm_states[i]
        intervals_out.append({
            "label": label,
            "readings": num_readings,
            "value": value,
            "alarm": alarm_state
        })
    
    return {"intervals": intervals_out, "summary": summary}
