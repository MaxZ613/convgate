import json
from math import ceil

def solve(data):
    readings = data["readings"]
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]
    
    # Step 1: Select readings (handle resents, remove suspects)
    # Group by time, keep only highest received (or first if tied)
    time_groups = {}
    for i, reading in enumerate(readings):
        t = reading["time"]
        if t not in time_groups:
            time_groups[t] = (reading, i)
        else:
            existing_reading, existing_idx = time_groups[t]
            if reading["received"] > existing_reading["received"]:
                time_groups[t] = (reading, i)
            elif reading["received"] == existing_reading["received"] and i < existing_idx:
                time_groups[t] = (reading, i)
    
    # Remove suspect readings
    selected_readings = [r for r, _ in time_groups.values() if not r["suspect"]]
    
    # Step 2: Group readings into intervals
    # Interval i covers (start + i*width, start + (i+1)*width]
    interval_readings = [[] for _ in range(count)]
    
    for reading in selected_readings:
        time = reading["time"]
        # Check which interval this reading falls into
        if time <= start:
            continue
        interval_idx = (time - start - 1) // width
        if 0 <= interval_idx < count:
            interval_readings[interval_idx].append(reading["value"])
    
    # Step 3: Calculate interval values with filling
    interval_values = [None] * count
    
    for i in range(count):
        if interval_readings[i]:
            # Median (lower of two middle values for even count)
            sorted_vals = sorted(interval_readings[i])
            n = len(sorted_vals)
            if n % 2 == 1:
                interval_values[i] = sorted_vals[n // 2]
            else:
                interval_values[i] = sorted_vals[n // 2 - 1]
    
    # Fill intervals
    for i in range(count):
        if interval_values[i] is None:
            # Try to fill from previous interval
            fill_count = 0
            j = i - 1
            while j >= 0 and interval_values[j] is None:
                j -= 1
            
            if j >= 0:
                # Count how many consecutive unfilled intervals we have
                consecutive_unfilled = 0
                k = j + 1
                while k <= i and interval_values[k] is None:
                    consecutive_unfilled += 1
                    k += 1
                
                if consecutive_unfilled <= max_fill:
                    interval_values[i] = interval_values[j]
    
    # Step 4: Alarm state
    alarm_state = [False] * count
    is_on = False
    
    for i in range(count):
        if interval_values[i] is not None:
            if not is_on and interval_values[i] >= alarm_on:
                is_on = True
            elif is_on and interval_values[i] < alarm_off:
                is_on = False
        alarm_state[i] = is_on
    
    # Step 5: Summary (percentile of non-filled, non-null values)
    summary_values = []
    for i in range(count):
        if interval_values[i] is not None and interval_readings[i]:  # Has readings (not filled)
            summary_values.append(interval_values[i])
    
    summary = None
    if summary_values:
        sorted_summary = sorted(summary_values)
        n = len(sorted_summary)
        pos = ceil(percentile * n / 100)
        summary = sorted_summary[pos - 1]
    
    # Step 6: Build output
    intervals = []
    for i in range(count):
        label = start + (i + 1) * width
        readings_count = len(interval_readings[i])
        value = interval_values[i]
        alarm = alarm_state[i]
        
        intervals.append({
            "label": label,
            "readings": readings_count,
            "value": value,
            "alarm": alarm
        })
    
    return {
        "intervals": intervals,
        "summary": summary
    }
