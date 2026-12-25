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
    
    # Step 1: Determine which interval each reading belongs to
    def get_interval_index(time):
        if time <= start or time > start + width * count:
            return None
        # Interval includes the second at which it ends, excludes the second at which it begins
        # So for time t, it belongs to interval i if: start + i*width < t <= start + (i+1)*width
        idx = (time - start - 1) // width
        if 0 <= idx < count:
            return idx
        return None
    
    # Step 2: Filter resent readings - keep only the one with highest received for each time
    # If tied on received, keep the first one in the list
    readings_by_time = defaultdict(list)
    for i, reading in enumerate(readings):
        readings_by_time[reading["time"]].append((i, reading))
    
    selected_readings = []
    for time, candidates in readings_by_time.items():
        # Sort by received (descending), then by original index (ascending)
        candidates.sort(key=lambda x: (-x[1]["received"], x[0]))
        selected_readings.append(candidates[0][1])
    
    # Step 3: Remove suspect readings
    selected_readings = [r for r in selected_readings if not r["suspect"]]
    
    # Step 4: Organize readings by interval
    interval_readings = defaultdict(list)
    for reading in selected_readings:
        idx = get_interval_index(reading["time"])
        if idx is not None:
            interval_readings[idx].append(reading["value"])
    
    # Step 5: Calculate interval values (median or filled)
    interval_values = [None] * count
    
    for i in range(count):
        if i in interval_readings and interval_readings[i]:
            values = sorted(interval_readings[i])
            n = len(values)
            # Median: with even number, take lower of two middle values
            if n % 2 == 1:
                median = values[n // 2]
            else:
                median = values[n // 2 - 1]
            interval_values[i] = median
    
    # Step 6: Fill intervals
    # Find first interval with a value
    first_with_value = None
    for i in range(count):
        if interval_values[i] is not None:
            first_with_value = i
            break
    
    if first_with_value is not None:
        # Fill backward from first interval with value (but can't fill before it)
        # Actually, re-reading: "intervals before the first one with readings" have no value
        # Only fill forward
        
        i = first_with_value + 1
        while i < count:
            if interval_values[i] is None:
                # Count consecutive empty intervals
                fill_start = i
                while i < count and interval_values[i] is None:
                    i += 1
                fill_end = i  # i is now the first interval with a value, or count
                
                fill_count = fill_end - fill_start
                
                if fill_count <= max_fill and fill_end < count:
                    # Fill with the value from fill_start - 1
                    fill_value = interval_values[fill_start - 1]
                    for j in range(fill_start, fill_end):
                        interval_values[j] = fill_value
            else:
                i += 1
    
    # Step 7: Calculate alarm state
    alarm_state = [False] * count
    alarm_on_state = False
    
    for i in range(count):
        if interval_values[i] is not None:
            if not alarm_on_state:
                if interval_values[i] >= alarm_on:
                    alarm_on_state = True
            else:
                if interval_values[i] < alarm_off:
                    alarm_on_state = False
        
        alarm_state[i] = alarm_on_state
    
    # Step 8: Build output intervals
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
    
    # Step 9: Calculate summary (percentile of non-filled, non-null values)
    summary_values = []
    for i in range(count):
        if interval_values[i] is not None and i in interval_readings and len(interval_readings[i]) > 0:
            summary_values.append(interval_values[i])
    
    summary = None
    if summary_values:
        summary_values_sorted = sorted(summary_values)
        n = len(summary_values_sorted)
        # Position is percentile * n / 100, rounded up, 1-indexed
        position = ceil(percentile * n / 100)
        # Convert to 0-indexed
        summary = summary_values_sorted[position - 1]
    
    return {
        "intervals": intervals,
        "summary": summary
    }
