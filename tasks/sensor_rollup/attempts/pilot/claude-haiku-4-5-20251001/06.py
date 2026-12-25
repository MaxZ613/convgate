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
    
    # Step 1: Determine which interval each reading belongs to
    # An interval includes the second at which it ends and excludes the second at which it begins
    # So reading at time t belongs to interval with label (start + k*width) where start + (k-1)*width < t <= start + k*width
    
    def get_interval_index(time):
        if time <= start:
            return None
        interval_index = (time - start + width - 1) // width  # ceiling division
        # Actually, let's reconsider: interval ends at start + k*width
        # It includes times where start + (k-1)*width < time <= start + k*width
        if time <= start:
            return None
        # time > start, so we want to find k such that start + (k-1)*width < time <= start + k*width
        # This gives us k = ceil((time - start) / width)
        interval_index = (time - start + width - 1) // width
        if interval_index > count:
            return None
        return interval_index - 1  # 0-indexed
    
    # Step 2: Filter readings - keep only the one with highest received for each time
    # If tied on received, keep the first one in the list
    readings_by_time = defaultdict(list)
    for idx, reading in enumerate(readings):
        readings_by_time[reading["time"]].append((idx, reading))
    
    selected_readings = []
    for time, candidates in readings_by_time.items():
        # Sort by received (descending), then by original index (ascending)
        best = max(candidates, key=lambda x: (x[1]["received"], -x[0]))
        selected_readings.append(best[1])
    
    # Step 3: Remove suspect readings
    selected_readings = [r for r in selected_readings if not r["suspect"]]
    
    # Step 4: Assign readings to intervals and calculate medians
    interval_readings = [[] for _ in range(count)]
    for reading in selected_readings:
        idx = get_interval_index(reading["time"])
        if idx is not None and 0 <= idx < count:
            interval_readings[idx].append(reading["value"])
    
    # Step 5: Calculate interval values with filling
    interval_values = [None] * count
    
    for i in range(count):
        if interval_readings[i]:
            sorted_vals = sorted(interval_readings[i])
            n = len(sorted_vals)
            # Median: with even number, take lower of two middle values
            median_idx = (n - 1) // 2
            interval_values[i] = sorted_vals[median_idx]
    
    # Step 6: Fill intervals
    # Find first interval with a value
    first_with_value = None
    for i in range(count):
        if interval_values[i] is not None:
            first_with_value = i
            break
    
    if first_with_value is not None:
        # Fill backward from first interval with value (but keep them as None)
        # Fill forward with max_fill limit
        for i in range(first_with_value + 1, count):
            if interval_values[i] is None:
                # Count consecutive empty intervals before this
                consecutive_empty = 0
                j = i - 1
                while j >= first_with_value and interval_values[j] is None:
                    consecutive_empty += 1
                    j -= 1
                
                if j >= 0 and interval_values[j] is not None and consecutive_empty < max_fill:
                    interval_values[i] = interval_values[j]
                elif consecutive_empty < max_fill and j >= 0:
                    # Already filled, continue the value
                    interval_values[i] = interval_values[i - 1]
    
    # Recalculate filling more carefully
    interval_values = [None] * count
    for i in range(count):
        if interval_readings[i]:
            sorted_vals = sorted(interval_readings[i])
            n = len(sorted_vals)
            median_idx = (n - 1) // 2
            interval_values[i] = sorted_vals[median_idx]
    
    # Fill: for each gap after first value, fill up to max_fill consecutive intervals
    first_value_idx = None
    for i in range(count):
        if interval_values[i] is not None:
            first_value_idx = i
            break
    
    if first_value_idx is not None:
        for i in range(first_value_idx + 1, count):
            if interval_values[i] is None:
                # Look back for the last non-None value
                fill_count = 0
                j = i - 1
                while j >= first_value_idx and interval_values[j] is None:
                    fill_count += 1
                    j -= 1
                
                if j >= 0 and fill_count < max_fill:
                    interval_values[i] = interval_values[j]
    
    # Step 7: Calculate alarm state
    alarm_state = [False] * count
    is_alarm_on = False
    
    for i in range(count):
        if interval_values[i] is not None:
            if not is_alarm_on and interval_values[i] >= alarm_on:
                is_alarm_on = True
            elif is_alarm_on and interval_values[i] < alarm_off:
                is_alarm_on = False
        
        alarm_state[i] = is_alarm_on
    
    # Step 8: Calculate summary (percentile of non-filled, non-null values)
    summary_values = []
    for i in range(count):
        if interval_values[i] is not None and interval_readings[i]:  # Has actual readings (not filled)
            summary_values.append(interval_values[i])
    
    summary = None
    if summary_values:
        sorted_summary = sorted(summary_values)
        n = len(sorted_summary)
        pos = ceil(percentile * n / 100)
        summary = sorted_summary[pos - 1]
    
    # Step 9: Build output
    intervals = []
    for i in range(count):
        label = start + (i + 1) * width
        readings_count = len(interval_readings[i])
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
