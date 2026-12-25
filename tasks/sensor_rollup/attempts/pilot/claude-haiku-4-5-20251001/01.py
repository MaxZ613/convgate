import json
from collections import defaultdict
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
    # If tied, keep the first one in the list
    readings_by_time = defaultdict(list)
    for idx, reading in enumerate(readings):
        readings_by_time[reading["time"]].append((idx, reading))
    
    selected_readings = []
    for time, candidates in readings_by_time.items():
        # Sort by received (descending), then by original index (ascending)
        candidates.sort(key=lambda x: (-x[1]["received"], x[0]))
        selected_readings.append(candidates[0][1])
    
    # Step 2: Remove suspect readings
    selected_readings = [r for r in selected_readings if not r["suspect"]]
    
    # Step 3: Assign readings to intervals
    interval_readings = defaultdict(list)
    for reading in selected_readings:
        time = reading["time"]
        # Find which interval this reading belongs to
        # Interval i (0-indexed) covers (start + i*width, start + (i+1)*width]
        if time <= start:
            continue
        interval_idx = (time - start - 1) // width
        if interval_idx < 0 or interval_idx >= count:
            continue
        interval_readings[interval_idx].append(reading["value"])
    
    # Step 4: Calculate interval values with filling
    interval_values = [None] * count
    
    for idx in range(count):
        if idx in interval_readings and interval_readings[idx]:
            values = sorted(interval_readings[idx])
            n = len(values)
            # Median: with even number, take lower of two middle values
            median_idx = (n - 1) // 2
            interval_values[idx] = values[median_idx]
    
    # Step 5: Fill intervals
    first_with_value = None
    for idx in range(count):
        if interval_values[idx] is not None:
            first_with_value = idx
            break
    
    if first_with_value is not None:
        for idx in range(first_with_value + 1, count):
            if interval_values[idx] is None:
                # Count consecutive empty intervals before this one
                fill_count = 0
                for j in range(idx - 1, first_with_value - 1, -1):
                    if interval_values[j] is None:
                        fill_count += 1
                    else:
                        break
                
                if fill_count < max_fill:
                    interval_values[idx] = interval_values[idx - 1]
    
    # Step 6: Calculate alarm state
    alarm_state = [False] * count
    is_alarm_on = False
    
    for idx in range(count):
        if interval_values[idx] is not None:
            if not is_alarm_on and interval_values[idx] >= alarm_on:
                is_alarm_on = True
            elif is_alarm_on and interval_values[idx] < alarm_off:
                is_alarm_on = False
        alarm_state[idx] = is_alarm_on
    
    # Step 7: Calculate summary
    summary = None
    values_for_summary = []
    for idx in range(count):
        if interval_values[idx] is not None and idx not in interval_readings or (idx in interval_readings and interval_readings[idx]):
            # Include only intervals with actual readings (not filled)
            if idx in interval_readings and interval_readings[idx]:
                values_for_summary.append(interval_values[idx])
    
    if values_for_summary:
        values_for_summary.sort()
        n = len(values_for_summary)
        pos = ceil(percentile * n / 100)
        summary = values_for_summary[pos - 1]
    
    # Step 8: Build output
    intervals = []
    for idx in range(count):
        label = start + (idx + 1) * width
        num_readings = len(interval_readings[idx]) if idx in interval_readings else 0
        value = interval_values[idx]
        alarm = alarm_state[idx]
        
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
