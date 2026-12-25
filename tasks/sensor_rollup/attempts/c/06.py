import json
import math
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
    
    # Step 1: Filter resent readings - keep only the one with highest 'received'
    # If tie, keep first in original list
    readings_by_time = defaultdict(list)
    for idx, reading in enumerate(readings):
        readings_by_time[reading["time"]].append((idx, reading))
    
    filtered_readings = []
    for time_key in readings_by_time:
        candidates = readings_by_time[time_key]
        # Sort by received (descending), then by original index (ascending)
        candidates.sort(key=lambda x: (-x[1]["received"], x[0]))
        filtered_readings.append(candidates[0][1])
    
    # Step 2: Remove suspect readings
    filtered_readings = [r for r in filtered_readings if not r["suspect"]]
    
    # Step 3: Assign readings to intervals
    interval_readings = defaultdict(list)
    for reading in filtered_readings:
        time = reading["time"]
        # Find which interval this reading belongs to
        # Interval i spans [start + i*width, start + (i+1)*width]
        # and includes the end, excludes the start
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
            # Median: lower of two middle values for even count
            if n % 2 == 1:
                median = values[n // 2]
            else:
                median = values[n // 2 - 1]
            interval_values[i] = median
    
    # Fill intervals
    first_with_value = None
    for i in range(count):
        if interval_values[i] is not None:
            first_with_value = i
            break
    
    if first_with_value is not None:
        # Fill before first value: leave as None
        # Fill after each value: up to max_fill consecutive intervals
        for i in range(first_with_value + 1, count):
            if interval_values[i] is None:
                # Count consecutive None values before this
                consecutive = 0
                j = i - 1
                while j >= first_with_value and interval_values[j] is None:
                    consecutive += 1
                    j -= 1
                
                if consecutive < max_fill:
                    # Fill with previous value
                    interval_values[i] = interval_values[i - 1]
    
    # Step 5: Determine alarm state
    alarm_state = False
    alarm_states = []
    
    for i in range(count):
        # Check if we should change alarm state
        if interval_values[i] is not None:
            if not alarm_state and interval_values[i] >= alarm_on:
                alarm_state = True
            elif alarm_state and interval_values[i] < alarm_off:
                alarm_state = False
        
        alarm_states.append(alarm_state)
    
    # Step 6: Calculate summary (percentile of non-filled, non-null values)
    summary_values = []
    for i in range(count):
        # Include only readings that came from actual data (not filled)
        if i in interval_readings and len(interval_readings[i]) > 0:
            summary_values.append(interval_values[i])
    
    summary = None
    if summary_values:
        sorted_values = sorted(summary_values)
        n = len(sorted_values)
        # Position is percentile * n / 100, rounded up, where position 1 is first
        pos = math.ceil(percentile * n / 100)
        pos = max(1, min(pos, n))  # Clamp to valid range
        summary = sorted_values[pos - 1]
    
    # Step 7: Build output
    intervals = []
    for i in range(count):
        label = start + (i + 1) * width
        num_readings = len(interval_readings[i]) if i in interval_readings else 0
        value = interval_values[i]
        alarm = alarm_states[i]
        
        # Determine if this interval was filled
        is_filled = num_readings == 0 and value is not None
        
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
