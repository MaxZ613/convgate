import json
from collections import defaultdict
from heapq import nlargest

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
        if t < start:
            continue
        
        window_index = (t - start) // width
        
        # Check if this window index is within our count
        if window_index >= count:
            continue
        
        # Add the value to the appropriate window and key
        windows[window_index][key] += value
    
    # Build the result
    result = []
    for window_dict in windows:
        if not window_dict:
            result.append([])
        else:
            # Get the top k entries by value (descending)
            # nlargest returns tuples of (key, value), sorted by value descending
            top_k = nlargest(k, window_dict.items(), key=lambda x: x[1])
            # Convert to the required format: [key, total]
            result.append([[key, total] for key, total in top_k])
    
    return result
