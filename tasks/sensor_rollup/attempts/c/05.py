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
    
    # Step 1: Filter readings - keep only the latest received for each time
    # Build a map of time -> list of (index, reading)
    time_groups = defaultdict(list)
    for idx, reading in enumerate(readings):
        time_groups[reading["time"]].append((idx, reading))
    
    # For each time, keep the one with highest received, breaking ties by earliest index
    selected_readings = {}
    for time, group in time_groups.items():
        best = min(group, key=lambda x: (-x[1]["received"], x[0]))
        selected_readings[time] = best[1]
    
    # Step 2: Remove suspect readings
    filtered_readings = {
        time: reading for time, reading in selected_readings.items()
        if not reading["suspect"]
    }
    
    # Step 3: Assign readings to intervals
    # An interval ends at start + i*width (inclusive) and starts at start + (i-1)*width (exclusive)
    interval_readings = defaultdict(list)
    
    for time, reading in filtered_readings.items():
        # Find which interval this reading belongs to
        # Interval i: (start + (i-1)*width, start + i*width]
        if time <= start:
            continue  # Before first interval
        
        # Calculate which interval: (time - start - 1) // width gives 0-indexed interval
        interval_idx = (time - start - 1) // width
        
        if interval_idx < count:
            interval_readings[interval_idx].append(reading["value"])
    
    # Step 4: Calculate interval values with filling
    interval_values = [None] * count
    
    for i in range(count):
        if i in interval_readings and interval_readings[i]:
            # Calculate median (lower middle for even count)
            values = sorted(interval_readings[i])
            n = len(values)
            if n % 2 == 1:
                median = values[n // 2]
            else:
                median = values[n // 2 - 1]
            interval_values[i] = median
    
    # Step 5: Fill intervals
    # Find first interval with a value
    first_with_value = None
    for i in range(count):
        if interval_values[i] is not None:
            first_with_value = i
            break
    
    if first_with_value is not None:
        # Fill gaps before first value are left as None
        # Fill gaps after first value
        i = first_with_value + 1
        while i < count:
            if interval_values[i] is None:
                # Count consecutive empty intervals
                fill_start = i
                while i < count and interval_values[i] is None:
                    i += 1
                # i is now at first non-empty or at count
                
                fill_count = i - fill_start
                if fill_count <= max_fill:
                    # Fill with value from fill_start - 1
                    for j in range(fill_start, i):
                        interval_values[j] = interval_values[fill_start - 1]
            else:
                i += 1
    
    # Step 6: Calculate alarm state
    alarm_state = [False] * count
    is_alarm_on = False
    
    for i in range(count):
        if interval_values[i] is not None:
            if not is_alarm_on and interval_values[i] >= alarm_on:
                is_alarm_on = True
            elif is_alarm_on and interval_values[i] < alarm_off:
                is_alarm_on = False
        
        alarm_state[i] = is_alarm_on
    
    # Step 7: Calculate summary
    summary = None
    values_for_summary = [interval_values[i] for i in range(count)
                         if interval_values[i] is not None and i in interval_readings and interval_readings[i]]
    
    if values_for_summary:
        values_for_summary.sort()
        n = len(values_for_summary)
        pos = ceil(percentile * n / 100)
        summary = values_for_summary[pos - 1]
    
    # Step 8: Build output
    intervals = []
    for i in range(count):
        label = start + (i + 1) * width
        readings_count = len(interval_readings[i]) if i in interval_readings else 0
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
