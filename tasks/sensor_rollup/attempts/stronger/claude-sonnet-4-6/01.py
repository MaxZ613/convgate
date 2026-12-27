import math

def solve(data):
    readings = data["readings"]
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]
    
    # Step 1: Select readings - for same time, keep highest received (first in list if tie)
    best = {}  # time -> (received, index, reading)
    for idx, r in enumerate(readings):
        t = r["time"]
        rec = r["received"]
        if t not in best:
            best[t] = (rec, idx, r)
        else:
            existing_rec, existing_idx, _ = best[t]
            if rec > existing_rec:
                best[t] = (rec, idx, r)
            # if equal received, keep first (lower index) - already stored
    
    selected = [item[2] for item in best.values()]
    
    # Step 2: Remove suspect readings
    selected = [r for r in selected if not r["suspect"]]
    
    # Step 3: Assign readings to intervals
    # Interval i: (start + i*width, start + (i+1)*width], label = start + (i+1)*width
    # An interval includes its end, excludes its beginning
    # interval_begin = start + i*width, interval_end = start + (i+1)*width
    # reading time t falls in interval i if: start + i*width < t <= start + (i+1)*width
    
    interval_readings = [[] for _ in range(count)]
    
    for r in selected:
        t = r["time"]
        # Find which interval: i such that start + i*width < t <= start + (i+1)*width
        # t > start + i*width => i < (t - start) / width
        # t <= start + (i+1)*width => i >= (t - start) / width - 1
        # i = ceil((t - start) / width) - 1
        offset = t - start
        if offset <= 0:
            continue  # before all intervals
        # i = ceil(offset / width) - 1
        i = math.ceil(offset / width) - 1
        if 0 <= i < count:
            interval_readings[i].append(r["value"])
    
    # Step 4: Compute interval values using median
    def median(vals):
        s = sorted(vals)
        n = len(s)
        if n == 0:
            return None
        # With even number, lower of two middle values
        # middle index (lower) = (n-1)//2 for lower middle
        # e.g. n=4: indices 0,1,2,3 -> middle two are 1,2 -> lower is index 1 = (4-1)//2 = 1 ✓
        # n=3: index 1 = (3-1)//2 = 1 ✓
        # n=2: index 0 = (2-1)//2 = 0 ✓ (lower of two)
        # n=1: index 0 ✓
        return s[(n - 1) // 2]
    
    raw_values = []
    for i in range(count):
        if interval_readings[i]:
            raw_values.append(median(interval_readings[i]))
        else:
            raw_values.append(None)
    
    # Step 5: Fill intervals
    # At most max_fill consecutive filled intervals
    final_values = list(raw_values)
    fill_count = 0
    last_value = None
    has_had_reading = False
    
    for i in range(count):
        if raw_values[i] is not None:
            last_value = raw_values[i]
            has_had_reading = True
            fill_count = 0
            final_values[i] = raw_values[i]
        else:
            if has_had_reading and fill_count < max_fill:
                final_values[i] = last_value
                fill_count += 1
            else:
                final_values[i] = None
                # If no reading yet, fill_count stays 0
                # If exceeded max_fill, keep None until next interval with readings
    
    # Step 6: Compute alarm state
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
    
    # Step 7: Compute summary (percentile of non-filled intervals with values)
    summary_values = []
    for i in range(count):
        if raw_values[i] is not None:
            summary_values.append(raw_values[i])
    
    if not summary_values:
        summary = None
    else:
        summary_values_sorted = sorted(summary_values)
        n = len(summary_values_sorted)
        pos = math.ceil(percentile * n / 100)
        pos = max(1, min(pos, n))  # clamp just in case
        summary = summary_values_sorted[pos - 1]
    
    # Step 8: Build output
    intervals = []
    for i in range(count):
        label = start + (i + 1) * width
        num_readings = len(interval_readings[i])
        value = final_values[i]
        alarm_state = alarm_states[i]
        intervals.append({
            "label": label,
            "readings": num_readings,
            "value": value,
            "alarm": alarm_state
        })
    
    return {"intervals": intervals, "summary": summary}
