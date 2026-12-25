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
    readings_by_time = {}
    for i, reading in enumerate(readings):
        time = reading["time"]
        if time not in readings_by_time:
            readings_by_time[time] = (reading, i)
        else:
            existing_reading, existing_idx = readings_by_time[time]
            if reading["received"] > existing_reading["received"]:
                readings_by_time[time] = (reading, i)
            elif reading["received"] == existing_reading["received"] and i < existing_idx:
                readings_by_time[time] = (reading, i)
    
    # Step 2: Remove suspect readings
    selected_readings = [r for r, _ in readings_by_time.values() if not r["suspect"]]
    
    # Step 3: Assign readings to intervals
    intervals_data = [[] for _ in range(count)]
    
    for reading in selected_readings:
        time = reading["time"]
        # Find which interval this reading belongs to
        # Interval i: (start + i*width, start + (i+1)*width]
        interval_idx = None
        for i in range(count):
            interval_start = start + i * width
            interval_end = start + (i + 1) * width
            if interval_start < time <= interval_end:
                interval_idx = i
                break
        
        if interval_idx is not None:
            intervals_data[interval_idx].append(reading["value"])
    
    # Step 4: Compute interval values with filling
    interval_values = [None] * count
    
    for i in range(count):
        if intervals_data[i]:
            interval_values[i] = median_low(intervals_data[i])
    
    # Fill intervals
    first_with_value = None
    for i in range(count):
        if interval_values[i] is not None:
            first_with_value = i
            break
    
    if first_with_value is not None:
        # Fill before first value: nothing
        # Fill after values
        for i in range(first_with_value + 1, count):
            if interval_values[i] is None:
                # Count consecutive empty intervals before this one
                fill_count = 0
                j = i - 1
                while j >= first_with_value and interval_values[j] is None:
                    fill_count += 1
                    j -= 1
                
                if fill_count < max_fill:
                    # Fill from the last non-empty value
                    last_value_idx = i - 1
                    while last_value_idx >= 0 and interval_values[last_value_idx] is None:
                        last_value_idx -= 1
                    if last_value_idx >= 0:
                        interval_values[i] = interval_values[last_value_idx]
    
    # Step 5: Compute alarm states
    alarm_state = False
    alarm_states = []
    
    for i in range(count):
        if interval_values[i] is not None:
            if not alarm_state and interval_values[i] >= alarm_on:
                alarm_state = True
            elif alarm_state and interval_values[i] < alarm_off:
                alarm_state = False
        alarm_states.append(alarm_state)
    
    # Step 6: Build output intervals
    output_intervals = []
    for i in range(count):
        label = start + (i + 1) * width
        readings_count = len(intervals_data[i])
        value = interval_values[i]
        alarm = alarm_states[i]
        
        output_intervals.append({
            "label": label,
            "readings": readings_count,
            "value": value,
            "alarm": alarm
        })
    
    # Step 7: Compute summary
    values_for_summary = [v for v in interval_values if v is not None and intervals_data[output_intervals[interval_values.index(v)]["label"] - start - 1] if interval_values.index(v) is not None else False]
    
    # Recalculate: values from intervals with actual readings (not filled)
    values_for_summary = []
    for i in range(count):
        if interval_values[i] is not None and len(intervals_data[i]) > 0:
            values_for_summary.append(interval_values[i])
    
    summary = None
    if values_for_summary:
        values_for_summary.sort()
        n = len(values_for_summary)
        pos = ceil(percentile * n / 100)
        summary = values_for_summary[pos - 1]
    
    return {
        "intervals": output_intervals,
        "summary": summary
    }
