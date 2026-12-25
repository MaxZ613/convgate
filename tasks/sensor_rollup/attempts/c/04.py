import json
from math import ceil
from statistics import median_low

def solve(data):
    readings = data["readings"]
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]
    
    # Step 1: Select the best reading for each time
    # Group readings by time, keep only the one with highest received
    best_by_time = {}
    for i, reading in enumerate(readings):
        time = reading["time"]
        if time not in best_by_time:
            best_by_time[time] = (i, reading)
        else:
            prev_idx, prev_reading = best_by_time[time]
            if reading["received"] > prev_reading["received"]:
                best_by_time[time] = (i, reading)
            elif reading["received"] == prev_reading["received"] and i < prev_idx:
                best_by_time[time] = (i, reading)
    
    # Step 2: Remove suspect readings
    selected_readings = [r for _, r in best_by_time.values() if not r["suspect"]]
    
    # Step 3: Group readings by interval
    intervals_data = [[] for _ in range(count)]
    for reading in selected_readings:
        time = reading["time"]
        # Interval includes the second at which it ends and excludes the second at which it begins
        # So interval i covers (start + i*width, start + (i+1)*width]
        for i in range(count):
            interval_start = start + i * width
            interval_end = start + (i + 1) * width
            if interval_start < time <= interval_end:
                intervals_data[i].append(reading["value"])
                break
    
    # Step 4: Calculate interval values
    interval_values = []
    has_value = []
    for i in range(count):
        if intervals_data[i]:
            # Median with even number of values takes the lower middle value
            value = median_low(intervals_data[i])
            interval_values.append(value)
            has_value.append(True)
        else:
            interval_values.append(None)
            has_value.append(False)
    
    # Step 5: Fill intervals
    for i in range(count):
        if has_value[i]:
            continue
        # Try to fill from previous interval
        fill_count = 0
        j = i - 1
        while j >= 0 and not has_value[j]:
            j -= 1
        
        if j >= 0:
            # Count consecutive unfilled intervals before this one
            fill_count = 0
            k = j + 1
            while k < i:
                fill_count += 1
                k += 1
            fill_count += 1  # Include current interval
            
            if fill_count <= max_fill:
                interval_values[i] = interval_values[j]
            else:
                # Too many fills, don't fill
                pass
    
    # Step 6: Alarm state
    alarm_state = False
    alarm_values = []
    for i in range(count):
        if interval_values[i] is not None:
            if not alarm_state and interval_values[i] >= alarm_on:
                alarm_state = True
            elif alarm_state and interval_values[i] < alarm_off:
                alarm_state = False
        alarm_values.append(alarm_state)
    
    # Step 7: Summary (percentile of non-filled, non-null values)
    actual_values = []
    for i in range(count):
        if interval_values[i] is not None and has_value[i]:
            actual_values.append(interval_values[i])
    
    summary = None
    if actual_values:
        actual_values.sort()
        n = len(actual_values)
        position = ceil(percentile * n / 100)
        # Position is 1-indexed, convert to 0-indexed
        summary = actual_values[position - 1]
    
    # Step 8: Build output
    intervals_output = []
    for i in range(count):
        label = start + (i + 1) * width
        readings_count = len(intervals_data[i])
        value = interval_values[i]
        alarm = alarm_values[i]
        
        intervals_output.append({
            "label": label,
            "readings": readings_count,
            "value": value,
            "alarm": alarm
        })
    
    return {
        "intervals": intervals_output,
        "summary": summary
    }
