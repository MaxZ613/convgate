def solve(data):
    readings = data["readings"]
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]
    
    # Step 1: Keep only the reading with highest 'received' per 'time'
    # If tie in received, keep the first one in the list (preserve order)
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
            # existing already has lower index if we process in order and don't replace on equal
    
    selected = [v[2] for v in best.values()]
    
    # Step 2: Remove suspect readings
    selected = [r for r in selected if not r["suspect"]]
    
    # Step 3: Assign readings to intervals
    # Interval i (0-indexed): covers (start + i*width, start + (i+1)*width]
    # label = start + (i+1)*width
    # A reading with time t falls in interval i if: start + i*width < t <= start + (i+1)*width
    
    intervals_readings = [[] for _ in range(count)]
    
    for r in selected:
        t = r["time"]
        # Find which interval: t > start + i*width and t <= start + (i+1)*width
        # i*width < t - start <= (i+1)*width
        # i < (t-start)/width <= i+1
        # i = ceil((t-start)/width) - 1
        offset = t - start
        if offset <= 0:
            continue
        # interval index: we need offset > i*width, so i < offset/width
        # and offset <= (i+1)*width, so i >= offset/width - 1
        i = (offset - 1) // width  # 0-indexed
        if 0 <= i < count:
            intervals_readings[i].append(r["value"])
    
    # Step 4: Compute median for each interval
    def median(vals):
        s = sorted(vals)
        n = len(s)
        if n == 0:
            return None
        # lower of two middle values for even
        return s[(n - 1) // 2]
    
    interval_values = []  # None means no readings
    interval_reading_counts = []
    
    for i in range(count):
        vals = intervals_readings[i]
        interval_reading_counts.append(len(vals))
        if vals:
            interval_values.append(median(vals))
        else:
            interval_values.append(None)
    
    # Step 5: Fill intervals
    # An interval without readings takes the value of the interval just before it
    # At most max_fill intervals in a row can be filled
    filled = [False] * count
    final_values = list(interval_values)
    
    consecutive_fill = 0
    for i in range(count):
        if interval_reading_counts[i] > 0:
            consecutive_fill = 0
        else:
            # Try to fill
            if i > 0 and final_values[i-1] is not None and consecutive_fill < max_fill:
                final_values[i] = final_values[i-1]
                filled[i] = True
                consecutive_fill += 1
            else:
                final_values[i] = None
                consecutive_fill = 0  # reset? No - if no value, reset fill count
                # Actually if we can't fill (no value before or exceeded max_fill), no value
                # consecutive_fill should reset to 0 because this interval has no value
                consecutive_fill = 0
    
    # Step 6: Alarm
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
    
    # Step 7: Summary - percentile of non-filled intervals with readings
    summary_vals = []
    for i in range(count):
        if interval_reading_counts[i] > 0:
            summary_vals.append(final_values[i])
    
    if not summary_vals:
        summary = None
    else:
        summary_vals.sort()
        n = len(summary_vals)
        import math
        pos = math.ceil(percentile * n / 100)
        pos = max(1, min(pos, n))
        summary = summary_vals[pos - 1]
    
    # Build output
    intervals_out = []
    for i in range(count):
        label = start + (i + 1) * width
        intervals_out.append({
            "label": label,
            "readings": interval_reading_counts[i],
            "value": final_values[i],
            "alarm": alarms[i]
        })
    
    return {"intervals": intervals_out, "summary": summary}
