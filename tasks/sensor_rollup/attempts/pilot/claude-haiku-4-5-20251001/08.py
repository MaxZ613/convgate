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
    
    # Step 1: Select readings - keep only the one with highest received time per time value
    readings_by_time = {}
    for i, reading in enumerate(readings):
        time = reading["time"]
        received = reading["received"]
        
        if time not in readings_by_time:
            readings_by_time[time] = (i, reading)
        else:
            prev_i, prev_reading = readings_by_time[time]
            if received > prev_reading["received"]:
                readings_by_time[time] = (i, reading)
            elif received == prev_reading["received"] and i < prev_i:
                readings_by_time[time] = (i, reading)
    
    # Step 2: Remove suspect readings
    selected_readings = [r for r in readings_by_time.values() if not r[1]["suspect"]]
    
    # Step 3: Group readings into intervals
    interval_readings = [[] for _ in range(count)]
    
    for _, reading in selected_readings:
        time = reading["time"]
        value = reading["value"]
        
        # Find which interval this reading belongs to
        # Interval i goes from start + i*width to start + (i+1)*width (inclusive end)
        for i in range(count):
            interval_start = start + i * width
            interval_end = start + (i + 1) * width
            
            if interval_start < time <= interval_end:
                interval_readings[i].append(value)
                break
    
    # Step 4: Calculate median for each interval
    interval_values = []
    for i in range(count):
        if interval_readings[i]:
            sorted_vals = sorted(interval_readings[i])
            n = len(sorted_vals)
            if n % 2 == 1:
                median = sorted_vals[n // 2]
            else:
                median = sorted_vals[n // 2 - 1]  # lower of two middle values
            interval_values.append(median)
        else:
            interval_values.append(None)
    
    # Step 5: Fill intervals
    for i in range(count):
        if interval_values[i] is None:
            # Try to fill from previous interval
            fill_count = 0
            j = i - 1
            while j >= 0 and interval_values[j] is None:
                j -= 1
            
            if j >= 0:
                # Count how many consecutive None values before this one
                fill_count = i - j - 1
                if fill_count < max_fill:
                    interval_values[i] = interval_values[j]
    
    # Step 6: Handle alarm state
    alarm_state = False
    alarm_states = []
    
    for i in range(count):
        value = interval_values[i]
        
        if value is not None:
            if not alarm_state and value >= alarm_on:
                alarm_state = True
            elif alarm_state and value < alarm_off:
                alarm_state = False
        
        alarm_states.append(alarm_state)
    
    # Step 7: Calculate summary (percentile of non-filled, non-null values)
    # We need to track which intervals had actual readings vs were filled
    actual_values = []
    for i in range(count):
        if interval_readings[i]:  # Had readings (not filled)
            actual_values.append(interval_values[i])
    
    summary = None
    if actual_values:
        sorted_vals = sorted(actual_values)
        n = len(sorted_vals)
        pos = ceil(percentile * n / 100)
        summary = sorted_vals[pos - 1]  # pos is 1-indexed
    
    # Step 8: Build output
    intervals = []
    for i in range(count):
        label = start + (i + 1) * width
        num_readings = len(interval_readings[i])
        value = interval_values[i]
        alarm = alarm_states[i]
        
        intervals.append({
            "label": label,
            "readings": num_readings,
            "value": value,
            "alarm": alarm
        })
    
    return {
        "intervals": intervals,
        "summary": summary
    }
