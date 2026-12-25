import json
from collections import defaultdict

def solve(data):
    events = data["events"]
    start = data["start"]
    width = data["width"]
    count = data["count"]
    k = data["k"]
    
    # Create windows
    windows = []
    for i in range(count):
        window_start = start + i * width
        window_end = start + (i + 1) * width
        windows.append((window_start, window_end))
    
    # Initialize result for each window
    result = [[] for _ in range(count)]
    
    # Process each event
    for event in events:
        t = event["t"]
        key = event["key"]
        value = event["value"]
        
        # Find which window(s) this event belongs to
        for window_idx, (window_start, window_end) in enumerate(windows):
            if window_start <= t < window_end:
                # This event belongs to this window
                # We'll aggregate in a dict first, then convert to list
                break
    
    # Better approach: use defaultdict for each window
    window_totals = [defaultdict(int) for _ in range(count)]
    
    for event in events:
        t = event["t"]
        key = event["key"]
        value = event["value"]
        
        # Find which window this event belongs to
        for window_idx, (window_start, window_end) in enumerate(windows):
            if window_start <= t < window_end:
                window_totals[window_idx][key] += value
                break
    
    # Convert to output format
    for window_idx in range(count):
        # Get all key-total pairs for this window
        pairs = [[key, total] for key, total in window_totals[window_idx].items()]
        
        # Sort by total descending, then by key for stability (though order doesn't matter for ties)
        pairs.sort(key=lambda x: (-x[1], x[0]))
        
        # Keep only top k
        result[window_idx] = pairs[:k]
    
    return result
