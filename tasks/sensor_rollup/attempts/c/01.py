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
    
    # Step 1: Select readings - keep only the one with highest received for each time
    # If tied on received, keep the first one in the original list
    readings_by_time = {}
    for i, reading in enumerate(readings):
        time = reading["time"]
        if time not in readings_by_time:
            readings_by_time[time] = (i, reading)
        else:
            prev_i, prev_reading = readings_by_time[time]
            if reading["received"] > prev_reading["received"]:
                readings_by_time[time] = (i, reading)
            elif reading["received"] == prev_reading["received"] and i < prev_i:
                readings_by_time[time] = (i, reading)
    
    selected_readings = [reading for _, reading in readings_by_time.values()]
    
    # Step 2: Remove suspect readings
    remaining_readings = [r for r in selected_readings if not r["suspect"]]
    
    # Step 3: Assign readings to intervals
    intervals_data = [{} for _ in range(count)]
    
    for reading in remaining_readings:
        time = reading["time"]
        # Find which interval this reading belongs to
        # Interval i goes from start + i*width (exclusive) to start + (i+1)*width (inclusive)
        interval_num = None
        for i in range(count):
            interval_start = start + i * width
            interval_end = start + (i + 1) * width
            if interval_start < time <= interval_end:
                interval_num = i
                break
        
        if interval_num is not None:
            if interval_num not in intervals_data[interval_num]:
                intervals_data[interval_num] = []
            intervals_data[interval_num].append(reading["value"])
    
    # Restructure - fix the above bug
    interval_values = [[] for _ in range(count)]
    for reading in remaining_readings:
        time = reading["time"]
        for i in range(count):
            interval_start = start + i * width
            interval_end = start + (i + 1) * width
            if interval_start < time <= interval_end:
                interval_values[i].append(reading["value"])
                break
    
    # Step 4: Calculate median for each interval
    interval_medians = [None] * count
    for i in range(count):
        if interval_values[i]:
            sorted_vals = sorted(interval_values[i])
            n = len(sorted_vals)
            # Lower of the two middle values for even count
            median_idx = (n - 1) // 2
            interval_medians[i] = sorted_vals[median_idx]
    
    # Step 5: Fill intervals
    filled_intervals = [False] * count
    i = 0
    while i < count:
        if interval_medians[i] is None:
            # Find the next interval with a value
            next_with_value = None
            for j in range(i + 1, count):
                if interval_medians[j] is not None:
                    next_with_value = j
                    break
            
            if next_with_value is None:
                # No more intervals with values, stop filling
                break
            
            # Fill up to max_fill intervals
            fill_count = min(max_fill, next_with_value - i)
            if i > 0 and interval_medians[i - 1] is not None:
                fill_value = interval_medians[i - 1]
                for j in range(i, i + fill_count):
                    interval_medians[j] = fill_value
                    filled_intervals[j] = True
            
            i = next_with_value
        else:
            i += 1
    
    # Step 6: Calculate alarm state for each interval
    alarm_state = [False] * count
    current_alarm = False
    
    for i in range(count):
        if interval_medians[i] is not None:
            if not current_alarm and interval_medians[i] >= alarm_on:
                current_alarm = True
            elif current_alarm and interval_medians[i] < alarm_off:
                current_alarm = False
        alarm_state[i] = current_alarm
    
    # Step 7: Calculate summary (percentile of non-filled interval values)
    summary_values = []
    for i in range(count):
        if interval_medians[i] is not None and not filled_intervals[i]:
            summary_values.append(interval_medians[i])
    
    summary = None
    if summary_values:
        sorted_summary = sorted(summary_values)
        n = len(sorted_summary)
        position = ceil(percentile * n / 100)
        summary = sorted_summary[position - 1]
    
    # Step 8: Build output
    intervals = []
    for i in range(count):
        label = start + (i + 1) * width
        readings_count = len(interval_values[i])
        value = interval_medians[i]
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
