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
    
    # Step 1: Determine interval boundaries
    intervals = []
    for i in range(count):
        interval_start = start + i * width
        interval_end = interval_start + width
        intervals.append({
            "index": i,
            "start": interval_start,
            "end": interval_end,
            "label": interval_end,
            "readings": [],
            "value": None,
            "alarm": False
        })
    
    # Step 2: Filter and deduplicate readings
    # Group by time, keep only highest received (or first if tied)
    time_groups = {}
    for idx, reading in enumerate(readings):
        t = reading["time"]
        if t not in time_groups or reading["received"] > time_groups[t]["received"]:
            time_groups[t] = (idx, reading)
        elif reading["received"] == time_groups[t]["received"] and idx < time_groups[t][0]:
            time_groups[t] = (idx, reading)
    
    selected_readings = [reading for _, reading in time_groups.values()]
    
    # Step 3: Remove suspect readings
    selected_readings = [r for r in selected_readings if not r["suspect"]]
    
    # Step 4: Assign readings to intervals
    for reading in selected_readings:
        t = reading["time"]
        # Find interval: interval includes end, excludes start
        # interval_start < t <= interval_end
        interval_idx = (t - start - 1) // width
        if 0 <= interval_idx < count:
            if start + interval_idx * width < t <= start + (interval_idx + 1) * width:
                intervals[interval_idx]["readings"].append(reading["value"])
    
    # Step 5: Compute interval values
    for interval in intervals:
        if interval["readings"]:
            # Median: with even count, take lower middle value
            vals = sorted(interval["readings"])
            n = len(vals)
            if n % 2 == 1:
                interval["value"] = vals[n // 2]
            else:
                interval["value"] = vals[n // 2 - 1]
    
    # Step 6: Fill empty intervals
    for i in range(count):
        if intervals[i]["value"] is None:
            # Try to fill from previous interval
            fill_count = 0
            for j in range(i - 1, -1, -1):
                if intervals[j]["value"] is not None:
                    # Check if we can fill (at most max_fill in a row)
                    if i - j - 1 <= max_fill:
                        intervals[i]["value"] = intervals[j]["value"]
                    break
                fill_count += 1
                if fill_count >= max_fill:
                    break
    
    # Step 7: Determine alarm state
    alarm_state = False
    for interval in intervals:
        if interval["value"] is not None:
            if not alarm_state and interval["value"] >= alarm_on:
                alarm_state = True
            elif alarm_state and interval["value"] < alarm_off:
                alarm_state = False
        interval["alarm"] = alarm_state
    
    # Step 8: Compute summary (percentile of non-filled, non-null values)
    actual_values = []
    for interval in intervals:
        if interval["value"] is not None and interval["readings"]:
            # Only include intervals with actual readings (not filled)
            actual_values.append(interval["value"])
    
    summary = None
    if actual_values:
        actual_values.sort()
        n = len(actual_values)
        pos = ceil(percentile * n / 100)
        summary = actual_values[pos - 1]
    
    # Step 9: Build output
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
