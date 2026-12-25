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
    
    # Step 1: Select readings - keep only the one with highest received for each time
    # If tied, keep the first one in the list
    readings_by_time = defaultdict(list)
    for idx, reading in enumerate(readings):
        readings_by_time[reading["time"]].append((idx, reading))
    
    selected_readings = []
    for time in readings_by_time:
        candidates = readings_by_time[time]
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
        # Interval i goes from start + i*width (exclusive) to start + (i+1)*width (inclusive)
        for i in range(count):
            interval_start = start + i * width
            interval_end = start + (i + 1) * width
            if interval_start < time <= interval_end:
                interval_readings[i].append(reading["value"])
                break
    
    # Step 4: Calculate interval values (median)
    interval_values = {}
    for i in range(count):
        if i in interval_readings and len(interval_readings[i]) > 0:
            vals = sorted(interval_readings[i])
            n = len(vals)
            # Lower of the two middle values for even count
            median = vals[(n - 1) // 2]
            interval_values[i] = median
    
    # Step 5: Fill intervals
    filled_intervals = set()
    for i in range(count):
        if i not in interval_values:
            # Try to fill from previous interval
            fill_count = 0
            j = i - 1
            while j >= 0 and j not in interval_values:
                fill_count += 1
                j -= 1
            
            if j >= 0 and fill_count <= max_fill:
                # We can fill from interval j
                interval_values[i] = interval_values[j]
                filled_intervals.add(i)
            else:
                # Check if we're within max_fill distance from a reading
                fill_count = 0
                for j in range(i - 1, -1, -1):
                    if j in interval_readings and len(interval_readings[j]) > 0:
                        if fill_count < max_fill:
                            interval_values[i] = interval_values[j]
                            filled_intervals.add(i)
                        break
                    fill_count += 1
    
    # Recalculate fills properly: fill up to max_fill consecutive empty intervals
    final_values = {}
    for i in range(count):
        if i in interval_values:
            final_values[i] = interval_values[i]
        else:
            # Look back for the last interval with a reading
            last_reading_idx = -1
            for j in range(i - 1, -1, -1):
                if j in interval_readings and len(interval_readings[j]) > 0:
                    last_reading_idx = j
                    break
            
            if last_reading_idx >= 0 and i - last_reading_idx <= max_fill:
                final_values[i] = final_values[last_reading_idx]
                filled_intervals.add(i)
    
    # Step 6: Calculate alarm state
    alarm_state = False
    alarm_states = []
    
    for i in range(count):
        if i in final_values:
            val = final_values[i]
            if val >= alarm_on:
                alarm_state = True
            elif val < alarm_off:
                alarm_state = False
        alarm_states.append(alarm_state)
    
    # Step 7: Build output
    intervals = []
    for i in range(count):
        label = start + (i + 1) * width
        reading_count = len(interval_readings.get(i, []))
        value = final_values.get(i, None)
        alarm = alarm_states[i]
        
        intervals.append({
            "label": label,
            "readings": reading_count,
            "value": value,
            "alarm": alarm
        })
    
    # Step 8: Calculate summary (percentile of non-filled, non-null values)
    summary_values = []
    for i in range(count):
        if i in final_values and i not in filled_intervals:
            summary_values.append(final_values[i])
    
    summary = None
    if summary_values:
        sorted_vals = sorted(summary_values)
        n = len(sorted_vals)
        pos = ceil(percentile * n / 100)
        summary = sorted_vals[pos - 1]
    
    return {
        "intervals": intervals,
        "summary": summary
    }
