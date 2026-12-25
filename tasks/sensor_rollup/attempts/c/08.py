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
    
    # Step 1: Filter readings to keep only the last received for each time
    readings_by_time = {}
    for i, reading in enumerate(readings):
        time = reading["time"]
        received = reading["received"]
        
        if time not in readings_by_time:
            readings_by_time[time] = (i, reading)
        else:
            prev_i, prev_reading = readings_by_time[time]
            if received > prev_reading["received"]:
                readings_by_time[time] = (i, reading)
            elif received == prev_reading["received"] and i < prev_i:
                readings_by_time[time] = (i, reading)
    
    # Step 2: Remove suspect readings
    filtered_readings = [reading for _, reading in readings_by_time.values() if not reading["suspect"]]
    
    # Step 3: Assign readings to intervals
    intervals = []
    for idx in range(count):
        interval_start = start + idx * width
        interval_end = interval_start + width
        label = interval_end
        
        # Readings fall in interval if interval_start < time <= interval_end
        interval_readings = [
            r["value"] for r in filtered_readings
            if interval_start < r["time"] <= interval_end
        ]
        
        intervals.append({
            "label": label,
            "readings": interval_readings,
            "value": None,
            "alarm": False
        })
    
    # Step 4: Calculate interval values (median)
    for interval in intervals:
        if interval["readings"]:
            sorted_vals = sorted(interval["readings"])
            n = len(sorted_vals)
            if n % 2 == 1:
                interval["value"] = sorted_vals[n // 2]
            else:
                interval["value"] = sorted_vals[n // 2 - 1]
    
    # Step 5: Fill intervals
    for idx in range(count):
        if intervals[idx]["value"] is None:
            # Try to fill from previous interval
            fill_count = 0
            for prev_idx in range(idx - 1, -1, -1):
                if intervals[prev_idx]["value"] is not None:
                    # Check if we can fill
                    gap = idx - prev_idx - 1
                    if gap <= max_fill:
                        intervals[idx]["value"] = intervals[prev_idx]["value"]
                    break
                else:
                    fill_count += 1
                    if fill_count > max_fill:
                        break
    
    # Step 6: Alarm logic
    alarm_state = False
    for interval in intervals:
        if interval["value"] is not None:
            if not alarm_state and interval["value"] >= alarm_on:
                alarm_state = True
            elif alarm_state and interval["value"] < alarm_off:
                alarm_state = False
        interval["alarm"] = alarm_state
    
    # Step 7: Calculate summary (percentile of non-filled, non-null values)
    non_filled_values = []
    for interval in intervals:
        if interval["value"] is not None and interval["readings"]:  # Has actual readings, not filled
            non_filled_values.append(interval["value"])
    
    summary = None
    if non_filled_values:
        sorted_vals = sorted(non_filled_values)
        n = len(sorted_vals)
        pos = ceil(percentile * n / 100)
        pos = max(1, min(pos, n))  # Clamp to valid range
        summary = sorted_vals[pos - 1]
    
    # Step 8: Format output
    result = {
        "intervals": [
            {
                "label": interval["label"],
                "readings": len(interval["readings"]),
                "value": interval["value"],
                "alarm": interval["alarm"]
            }
            for interval in intervals
        ],
        "summary": summary
    }
    
    return result
