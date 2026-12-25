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
    
    # Step 1: Select readings - keep only the one with highest received time per time value
    reading_by_time = {}
    for i, reading in enumerate(readings):
        time = reading["time"]
        received = reading["received"]
        
        if time not in reading_by_time:
            reading_by_time[time] = (i, reading)
        else:
            prev_i, prev_reading = reading_by_time[time]
            if received > prev_reading["received"]:
                reading_by_time[time] = (i, reading)
            elif received == prev_reading["received"] and i < prev_i:
                reading_by_time[time] = (i, reading)
    
    # Step 2: Remove suspect readings
    selected_readings = [r for _, r in reading_by_time.values() if not r["suspect"]]
    
    # Step 3: Assign readings to intervals and compute medians
    interval_readings = defaultdict(list)
    for reading in selected_readings:
        time = reading["time"]
        value = reading["value"]
        
        # Find which interval this reading belongs to
        # Interval i goes from start + i*width (exclusive) to start + (i+1)*width (inclusive)
        if time <= start:
            continue
        
        interval_idx = (time - start - 1) // width
        if interval_idx < 0 or interval_idx >= count:
            continue
        
        interval_readings[interval_idx].append(value)
    
    # Step 4: Compute interval values with filling
    interval_values = [None] * count
    
    for idx in range(count):
        if idx in interval_readings:
            values = sorted(interval_readings[idx])
            n = len(values)
            # Lower median for even number of values
            median_idx = (n - 1) // 2
            interval_values[idx] = values[median_idx]
    
    # Fill intervals: at most max_fill consecutive empty intervals
    for idx in range(count):
        if interval_values[idx] is None:
            # Try to fill from previous interval
            fill_count = 0
            prev_idx = idx - 1
            while prev_idx >= 0 and fill_count < max_fill:
                if interval_values[prev_idx] is not None:
                    interval_values[idx] = interval_values[prev_idx]
                    break
                prev_idx -= 1
                fill_count += 1
    
    # Step 5: Determine alarm state
    alarm_states = [False] * count
    alarm_on_state = False
    
    for idx in range(count):
        if interval_values[idx] is not None:
            if not alarm_on_state and interval_values[idx] >= alarm_on:
                alarm_on_state = True
            elif alarm_on_state and interval_values[idx] < alarm_off:
                alarm_on_state = False
        
        alarm_states[idx] = alarm_on_state
    
    # Step 6: Build output intervals
    output_intervals = []
    for idx in range(count):
        label = start + (idx + 1) * width
        num_readings = len(interval_readings[idx])
        value = interval_values[idx]
        alarm = alarm_states[idx]
        
        output_intervals.append({
            "label": label,
            "readings": num_readings,
            "value": value,
            "alarm": alarm
        })
    
    # Step 7: Compute summary (percentile of non-filled, non-null values)
    summary_values = []
    for idx in range(count):
        # Only include intervals that have actual readings (not filled)
        if idx in interval_readings and interval_readings[idx]:
            summary_values.append(interval_values[idx])
    
    summary = None
    if summary_values:
        sorted_values = sorted(summary_values)
        n = len(sorted_values)
        # Position is 1-indexed, so we need percentile * n / 100 rounded up
        position = math.ceil(percentile * n / 100)
        # Convert to 0-indexed
        summary = sorted_values[position - 1]
    
    return {
        "intervals": output_intervals,
        "summary": summary
    }
