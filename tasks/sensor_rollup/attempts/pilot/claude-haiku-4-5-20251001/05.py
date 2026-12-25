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
    
    # Step 1: Select the best reading for each time
    readings_by_time = {}
    for i, reading in enumerate(readings):
        time = reading["time"]
        received = reading["received"]
        
        if time not in readings_by_time:
            readings_by_time[time] = (i, reading)
        else:
            prev_i, prev_reading = readings_by_time[time]
            if received > prev_reading["received"] or (received == prev_reading["received"] and i < prev_i):
                readings_by_time[time] = (i, reading)
    
    # Step 2: Remove suspect readings
    selected_readings = [reading for _, reading in readings_by_time.values() if not reading["suspect"]]
    
    # Step 3: Assign readings to intervals and compute medians
    intervals_data = []
    for interval_idx in range(count):
        interval_start = start + interval_idx * width
        interval_end = interval_start + width
        
        # Readings fall in interval if interval_start < time <= interval_end
        interval_readings = [r["value"] for r in selected_readings 
                            if interval_start < r["time"] <= interval_end]
        
        intervals_data.append({
            "label": interval_end,
            "readings": interval_readings,
            "value": None,
            "alarm": False
        })
    
    # Step 4: Compute medians for intervals with readings
    for interval in intervals_data:
        if interval["readings"]:
            sorted_vals = sorted(interval["readings"])
            n = len(sorted_vals)
            # Lower of the two middle values for even number
            median_idx = (n - 1) // 2
            interval["value"] = sorted_vals[median_idx]
    
    # Step 5: Fill intervals without values
    first_with_value = None
    for i, interval in enumerate(intervals_data):
        if interval["value"] is not None:
            first_with_value = i
            break
    
    if first_with_value is not None:
        for i in range(first_with_value + 1, len(intervals_data)):
            if intervals_data[i]["value"] is None:
                # Look back for the last interval with a value
                fill_count = 0
                j = i - 1
                while j >= first_with_value and intervals_data[j]["value"] is None:
                    fill_count += 1
                    j -= 1
                
                if j >= first_with_value and fill_count <= max_fill:
                    intervals_data[i]["value"] = intervals_data[j]["value"]
    
    # Step 6: Compute alarm states
    alarm_state = False
    for interval in intervals_data:
        if interval["value"] is not None:
            if not alarm_state and interval["value"] >= alarm_on:
                alarm_state = True
            elif alarm_state and interval["value"] < alarm_off:
                alarm_state = False
        interval["alarm"] = alarm_state
    
    # Step 7: Compute summary (percentile of non-filled, non-null values)
    actual_values = [interval["value"] for interval in intervals_data 
                    if interval["value"] is not None and interval["readings"]]
    
    summary = None
    if actual_values:
        sorted_vals = sorted(actual_values)
        n = len(sorted_vals)
        pos = ceil(percentile * n / 100)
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
            for interval in intervals_data
        ],
        "summary": summary
    }
    
    return result
