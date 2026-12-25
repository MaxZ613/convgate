import json
from collections import defaultdict

def solve(data):
    events = data["events"]
    start = data["start"]
    width = data["width"]
    count = data["count"]
    k = data["k"]
    
    # Create count windows, each covering [start + i*width, start + (i+1)*width)
    windows = []
    for i in range(count):
        window_start = start + i * width
        window_end = start + (i + 1) * width
        windows.append((window_start, window_end))
    
    # For each window, track key -> total value
    window_data = [defaultdict(int) for _ in range(count)]
    
    # Process each event
    for event in events:
        t = event["t"]
        key = event["key"]
        value = event["value"]
        
        # Find which window this event belongs to
        for i, (window_start, window_end) in enumerate(windows):
            if window_start <= t < window_end:
                window_data[i][key] += value
                break
    
    # For each window, get top k keys by total value
    result = []
    for i in range(count):
        # Get all key-total pairs for this window
        pairs = list(window_data[i].items())
        
        # Sort by total (descending), then by key for stability
        pairs.sort(key=lambda x: (-x[1], x[0]))
        
        # Take top k
        top_k = pairs[:k]
        
        # Format as list of [key, total] pairs
        window_result = [[key, total] for key, total in top_k]
        result.append(window_result)
    
    return result
