import json
from math import ceil
from collections import defaultdict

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
    best_readings = {}
    for reading in readings:
        time = reading["time"]
        received = reading["received"]
        
        if time not in best_readings:
            best_readings[time] = reading
        else:
            existing = best_readings[time]
            if received > existing["received"]:
                best_readings[time] = reading
            elif received == existing["received"]:
                # Keep the first one in the input order (already there)
                pass
    
    # Step 2: Remove suspect readings
    filtered_readings = [r for r in best_readings.values() if not r["suspect"]]
    
    # Step 3: Assign readings to intervals
    interval_readings = defaultdict(list)
    for reading in filtered_readings:
        time = reading["time"]
        # Find which interval this reading belongs to
        # Interval i (0-indexed) has range (start + i*width, start + (i+1)*width]
        # So reading at time t belongs to interval i if start + i*width < t <= start + (i+1)*width
        
        for i in range(count):
            interval_start = start + i * width
            interval_end = start + (i + 1) * width
            if interval_start < time <= interval_end:
                interval_readings[i].append(reading["value"])
                break
    
    # Step 4: Calculate interval values with filling
    interval_values = [None] * count
    
    for i in range(count):
        if i in interval_readings and len(interval_readings[i]) > 0:
            values = sorted(interval_readings[i])
            n = len(values)
            if n % 2 == 1:
                median = values[n // 2]
            else:
                median = values[n // 2 - 1]  # Lower of two middle values
            interval_values[i] = median
    
    # Fill intervals
    for i in range(count):
        if interval_values[i] is None:
            # Try to fill from previous interval
            fill_count = 0
            j = i - 1
            while j >= 0 and interval_values[j] is None:
                j -= 1
            
            if j >= 0:
                # Found a previous interval with a value
                # Check if we can fill up to max_fill
                consecutive_empty = i - j - 1
                if consecutive_empty < max_fill:
                    interval_values[i] = interval_values[j]
    
    # Step 5: Determine alarm state
    alarm_state = [False] * count
    current_alarm = False
    
    for i in range(count):
        if interval_values[i] is not None:
            if not current_alarm and interval_values[i] >= alarm_on:
                current_alarm = True
            elif current_alarm and interval_values[i] < alarm_off:
                current_alarm = False
        alarm_state[i] = current_alarm
    
    # Step 6: Calculate summary
    summary = None
    values_for_summary = []
    for i in range(count):
        if i in interval_readings and len(interval_readings[i]) > 0:
            values_for_summary.append(interval_values[i])
    
    if values_for_summary:
        values_for_summary.sort()
        n = len(values_for_summary)
        pos = ceil(percentile * n / 100)
        summary = values_for_summary[pos - 1]
    
    # Step 7: Build output
    intervals = []
    for i in range(count):
        label = start + (i + 1) * width
        reading_count = len(interval_readings[i]) if i in interval_readings else 0
        value = interval_values[i]
        alarm = alarm_state[i]
        
        intervals.append({
            "label": label,
            "readings": reading_count,
            "value": value,
            "alarm": alarm
        })
    
    return {
        "intervals": intervals,
        "summary": summary
    }
