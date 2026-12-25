import json
from collections import defaultdict

def solve(data):
    events = data["events"]
    start = data["start"]
    width = data["width"]
    count = data["count"]
    k = data["k"]
    
    # Create count windows
    windows = [defaultdict(int) for _ in range(count)]
    
    # Process each event
    for event in events:
        t = event["t"]
        key = event["key"]
        value = event["value"]
        
        # Determine which window this event belongs to
        # Window i covers [start + i*width, start + (i+1)*width)
        if t < start or t >= start + count * width:
            # Event is outside all windows
            continue
        
        window_index = (t - start) // width
        if 0 <= window_index < count:
            windows[window_index][key] += value
    
    # Format output
    result = []
    for window_dict in windows:
        if not window_dict:
            result.append([])
        else:
            # Sort by total (descending), then take top k
            sorted_items = sorted(window_dict.items(), key=lambda x: x[1], reverse=True)
            top_k = sorted_items[:k]
            # Convert to list of [key, total] pairs with total as int
            window_result = [[key, int(total)] for key, total in top_k]
            result.append(window_result)
    
    return result
