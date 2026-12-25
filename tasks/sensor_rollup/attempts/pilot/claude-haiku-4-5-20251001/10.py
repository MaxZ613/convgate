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
    
    # Step 1: Filter readings to keep only the latest received for each time
    readings_by_time = defaultdict(list)
    for reading in readings:
        readings_by_time[reading["time"]].append(reading)
    
    filtered_readings = []
    for time, group in readings_by_time.items():
        # Find max received time
        max_received = max(r["received"] for r in group)
        # Get all with max received
        candidates = [r for r in group if r["received"] == max_received]
        # Take first in original order
        filtered_readings.append(candidates[0])
    
    # Step 2: Remove suspect readings
    filtered_readings = [r for r in filtered_readings if not r["suspect"]]
    
    # Step 3: Assign readings to intervals
    interval_readings = defaultdict(list)
    for reading in filtered_readings:
        time = reading["time"]
        # Find which interval this reading belongs to
        # Interval i goes from start + i*width (exclusive) to start + (i+1)*width (inclusive)
        for i in range(count):
            interval_start = start + i * width
            interval_end = start + (i + 1) * width
            if interval_start < time <= interval_end:
                interval_readings[i].append(reading["value"])
                break
    
    # Step 4: Calculate interval values (median or filled)
    interval_values = [None] * count
    has_reading = [False] * count
    
    for i in range(count):
        if i in interval_readings and len(interval_readings[i]) > 0:
            values = sorted(interval_readings[i])
            n = len(values)
            if n % 2 == 1:
                median = values[n // 2]
            else:
                median = values[n // 2 - 1]  # lower of two middle values
            interval_values[i] = median
            has_reading[i] = True
    
    # Step 5: Fill intervals
    for i in range(count):
        if interval_values[i] is None and has_reading[i] == False:
            # Try to fill from previous interval
            fill_count = 0
            j = i - 1
            while j >= 0 and interval_values[j] is not None and has_reading[j] == False and fill_count < max_fill:
                j -= 1
                fill_count += 1
            
            if j >= 0 and interval_values[j] is not None:
                # Can fill from j
                remaining_fill = max_fill - (i - j - 1)
                if remaining_fill > 0:
                    interval_values[i] = interval_values[j]
    
    # Step 6: Determine alarm state
    alarm_state = [False] * count
    current_alarm = False
    
    for i in range(count):
        if interval_values[i] is not None:
            if not current_alarm and interval_values[i] >= alarm_on:
                current_alarm = True
            elif current_alarm and interval_values[i] < alarm_off:
                current_alarm = False
        alarm_state[i] = current_alarm
    
    # Step 7: Calculate summary
    values_for_summary = [interval_values[i] for i in range(count) 
                          if interval_values[i] is not None and has_reading[i]]
    
    if len(values_for_summary) == 0:
        summary = None
    else:
        values_for_summary.sort()
        n = len(values_for_summary)
        pos = math.ceil(percentile * n / 100)
        summary = values_for_summary[pos - 1]
    
    # Step 8: Build output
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
