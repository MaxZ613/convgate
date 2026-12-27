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
    
    # Select best reading per time (highest received; first in list wins ties)
    best = {}
    for idx, r in enumerate(readings):
        t = r["time"]
        if t not in best:
            best[t] = (r["received"], idx, r)
        else:
            if r["received"] > best[t][0]:
                best[t] = (r["received"], idx, r)
    
    # Remove suspect
    selected = [v[2] for v in best.values() if not v[2]["suspect"]]
    
    # Assign to intervals
    interval_readings = [[] for _ in range(count)]
    for r in selected:
        t = r["time"]
        if t <= start:
            continue
        offset = t - start
        i = math.ceil(offset / width) - 1
        if 0 <= i < count:
            interval_readings[i].append(r["value"])
    
    def median(vals):
        s = sorted(vals)
        return s[(len(s) - 1) // 2]
    
    # Compute raw interval values
    interval_values = []
    interval_counts = []
    for i in range(count):
        vals = interval_readings[i]
        interval_counts.append(len(vals))
        interval_values.append(median(vals) if vals else None)
    
    # Fill intervals
    final_values = list(interval_values)
    last_value = None
    fill_run = 0
    
    for i in range(count):
        if interval_values[i] is not None:
            # Real reading
            last_value = interval_values[i]
            fill_run = 0
        else:
            # No reading - try to fill
            if last_value is not None and fill_run < max_fill:
                final_values[i] = last_value
                fill_run += 1
            else:
                final_values[i] = None
                # Reset fill_run if we're in a no-value gap 
                # (the next real reading starts fresh)
                # But actually fill_run tracks consecutive fills,
                # a no-value gap means fill_run should reset for future fills
                # However if last_value is None (before first reading), 
                # fill_run is irrelevant
                # If we exceeded max_fill, we still can't fill until next real reading
                # The spec says "at most max_fill in a row" - a gap resets this
                # Actually no: "Any further intervals up to the next one with readings have no value"
                # So once we exceed max_fill, everything until next reading has no value
                # fill_run just keeps growing past max_fill which is fine
                fill_run += 1
    
    # Alarm state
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
    
    # Summary: percentile of actual (non-filled) interval values
    summary_vals = sorted(v for v in interval_values if v is not None)
    
    if not summary_vals:
        summary = None
    else:
        n = len(summary_vals)
        pos = math.ceil(percentile * n / 100)
        summary = summary_vals[pos - 1]
    
    # Build output
    intervals = []
    for i in range(count):
        intervals.append({
            "label": start + (i + 1) * width,
            "readings": interval_counts[i],
            "value": final_values[i],
            "alarm": alarms[i]
        })
    
    return {"intervals": intervals, "summary": summary}
