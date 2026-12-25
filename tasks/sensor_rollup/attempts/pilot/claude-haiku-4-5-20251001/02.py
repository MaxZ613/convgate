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
    
    # Step 1: Deduplicate readings by time, keeping highest received
    readings_by_time = {}
    for i, reading in enumerate(readings):
        time = reading["time"]
        received = reading["received"]
        
        if time not in readings_by_time:
            readings_by_time[time] = (i, reading)
        else:
            prev_i, prev_reading = readings_by_time[time]
            if received > prev_reading["received"] or (received == prev_reading["received"] and i < prev_i):
                readings_by_time[time] = (i, reading)
    
    # Step 2: Remove suspect readings
    deduplicated = [reading for _, reading in readings_by_time.values() if not reading["suspect"]]
    
    # Step 3: Assign readings to intervals
    intervals_data = [[] for _ in range(count)]
    
    for reading in deduplicated:
        time = reading["time"]
        value = reading["value"]
        
        # Determine which interval this reading falls into
        # Interval i covers (start + i*width, start + (i+1)*width]
        for i in range(count):
            interval_start = start + i * width
            interval_end = start + (i + 1) * width
            
            if interval_start < time <= interval_end:
                intervals_data[i].append(value)
                break
    
    # Step 4: Calculate interval values with filling
    interval_values = [None] * count
    
    for i in range(count):
        if intervals_data[i]:
            # Calculate median (lower middle value for even count)
            sorted_vals = sorted(intervals_data[i])
            n = len(sorted_vals)
            median = sorted_vals[(n - 1) // 2]
            interval_values[i] = median
    
    # Step 5: Fill intervals
    for i in range(count):
        if interval_values[i] is None:
            # Try to fill from previous interval
            fill_count = 0
            j = i - 1
            while j >= 0 and interval_values[j] is None:
                j -= 1
            
            if j >= 0:
                # Found a previous interval with a value
                fill_count = i - j - 1
                if fill_count <= max_fill:
                    interval_values[i] = interval_values[j]
    
    # Step 6: Alarm tracking
    alarm_state = False
    alarm_states = []
    
    for i in range(count):
        if interval_values[i] is not None:
            if alarm_state:
                if interval_values[i] < alarm_off:
                    alarm_state = False
            else:
                if interval_values[i] >= alarm_on:
                    alarm_state = True
        
        alarm_states.append(alarm_state)
    
    # Step 7: Build output intervals
    output_intervals = []
    for i in range(count):
        label = start + (i + 1) * width
        reading_count = len(intervals_data[i])
        value = interval_values[i]
        alarm = alarm_states[i]
        
        output_intervals.append({
            "label": label,
            "readings": reading_count,
            "value": value,
            "alarm": alarm
        })
    
    # Step 8: Calculate summary
    summary = None
    actual_values = [v for v in interval_values if v is not None and intervals_data[interval_values.index(v)]]
    
    # Only include values from intervals with actual readings (not filled)
    actual_values = []
    for i in range(count):
        if interval_values[i] is not None and len(intervals_data[i]) > 0:
            actual_values.append(interval_values[i])
    
    if actual_values:
        sorted_vals = sorted(actual_values)
        n = len(sorted_vals)
        pos = ceil(percentile * n / 100)
        summary = sorted_vals[pos - 1]
    
    return {
        "intervals": output_intervals,
        "summary": summary
    }
