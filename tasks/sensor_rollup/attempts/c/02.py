import json
from math import ceil
from statistics import median_low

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
    # If tied on received, keep the first one in the list
    reading_map = {}
    for idx, reading in enumerate(readings):
        time = reading["time"]
        received = reading["received"]
        
        if time not in reading_map:
            reading_map[time] = (idx, reading)
        else:
            existing_idx, existing_reading = reading_map[time]
            if received > existing_reading["received"]:
                reading_map[time] = (idx, reading)
            elif received == existing_reading["received"] and idx < existing_idx:
                reading_map[time] = (idx, reading)
    
    # Step 2: Remove suspect readings
    selected_readings = [r for _, r in reading_map.values() if not r["suspect"]]
    
    # Step 3: Assign readings to intervals
    intervals_data = []
    for i in range(count):
        interval_start = start + i * width
        interval_end = interval_start + width
        label = interval_end
        
        # Find readings that fall in this interval: interval_start < time <= interval_end
        interval_readings = [r["value"] for r in selected_readings 
                            if interval_start < r["time"] <= interval_end]
        intervals_data.append({
            "label": label,
            "readings": interval_readings,
            "value": None,
            "alarm": False
        })
    
    # Step 4: Compute interval values with median
    for interval in intervals_data:
        if interval["readings"]:
            interval["value"] = median_low(interval["readings"])
    
    # Step 5: Fill intervals
    for i in range(count):
        if intervals_data[i]["value"] is None:
            # Try to fill from previous interval
            fill_count = 0
            j = i - 1
            while j >= 0 and intervals_data[j]["value"] is None:
                j -= 1
            
            if j >= 0:
                # Found a previous interval with value
                fill_count = i - j - 1
                if fill_count <= max_fill:
                    intervals_data[i]["value"] = intervals_data[j]["value"]
    
    # Step 6: Determine alarm state for each interval
    alarm_state = False
    for interval in intervals_data:
        if interval["value"] is not None:
            if not alarm_state and interval["value"] >= alarm_on:
                alarm_state = True
            elif alarm_state and interval["value"] < alarm_off:
                alarm_state = False
        interval["alarm"] = alarm_state
    
    # Step 7: Calculate summary (percentile of non-filled interval values)
    non_filled_values = []
    for interval in intervals_data:
        if interval["value"] is not None and interval["readings"]:
            non_filled_values.append(interval["value"])
    
    summary = None
    if non_filled_values:
        non_filled_values.sort()
        n = len(non_filled_values)
        position = ceil(percentile * n / 100)
        # position is 1-indexed, so we use position - 1 for 0-indexed array
        summary = non_filled_values[position - 1]
    
    # Step 8: Build output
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
