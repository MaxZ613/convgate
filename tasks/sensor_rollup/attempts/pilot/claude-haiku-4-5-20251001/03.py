import json
from math import ceil
from statistics import median

def solve(data):
    readings = data["readings"]
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]
    
    # Step 1: Deduplicate readings by time, keeping highest received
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
    deduplicated_readings = [r for r, _ in readings_by_time.values() if not r["suspect"]]
    
    # Step 3: Assign readings to intervals and compute interval values
    intervals_data = []
    for interval_idx in range(count):
        interval_start = start + interval_idx * width
        interval_end = interval_start + width
        
        # Readings in this interval: time > interval_start and time <= interval_end
        interval_readings = [
            r["value"] for r in deduplicated_readings
            if interval_start < r["time"] <= interval_end
        ]
        
        if interval_readings:
            # Compute median (lower middle value for even count)
            sorted_values = sorted(interval_readings)
            n = len(sorted_values)
            if n % 2 == 1:
                value = sorted_values[n // 2]
            else:
                value = sorted_values[n // 2 - 1]
        else:
            value = None
        
        intervals_data.append({
            "label": interval_end,
            "readings": len(interval_readings),
            "value": value,
            "original_idx": interval_idx
        })
    
    # Step 4: Fill intervals
    for interval_idx in range(count):
        if intervals_data[interval_idx]["value"] is None:
            # Try to fill from previous intervals
            fill_count = 0
            for prev_idx in range(interval_idx - 1, -1, -1):
                if intervals_data[prev_idx]["readings"] > 0:
                    # Found an interval with readings
                    if fill_count < max_fill:
                        intervals_data[interval_idx]["value"] = intervals_data[prev_idx]["value"]
                    break
                else:
                    fill_count += 1
                    if fill_count >= max_fill:
                        break
    
    # Step 5: Compute alarm states
    alarm_state = False
    alarm_states = []
    
    for interval_idx in range(count):
        if intervals_data[interval_idx]["value"] is not None:
            value = intervals_data[interval_idx]["value"]
            if value >= alarm_on:
                alarm_state = True
            elif value < alarm_off:
                alarm_state = False
        
        alarm_states.append(alarm_state)
    
    # Step 6: Compute summary (percentile of non-filled, non-null values)
    summary_values = []
    for interval_idx in range(count):
        if intervals_data[interval_idx]["readings"] > 0:
            # Only include intervals that had actual readings
            summary_values.append(intervals_data[interval_idx]["value"])
    
    summary = None
    if summary_values:
        sorted_summary = sorted(summary_values)
        n = len(sorted_summary)
        position = ceil(percentile * n / 100)
        summary = sorted_summary[position - 1]
    
    # Step 7: Build output
    output_intervals = []
    for interval_idx in range(count):
        output_intervals.append({
            "label": intervals_data[interval_idx]["label"],
            "readings": intervals_data[interval_idx]["readings"],
            "value": intervals_data[interval_idx]["value"],
            "alarm": alarm_states[interval_idx]
        })
    
    return {
        "intervals": output_intervals,
        "summary": summary
    }
