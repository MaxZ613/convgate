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
    
    # Group events by window and aggregate by key
    window_data = [dict() for _ in range(count)]
    
    for event in events:
        t = event["t"]
        key = event["key"]
        value = event["value"]
        
        # Find which window(s) this event belongs to
        for i, (window_start, window_end) in enumerate(windows):
            if window_start <= t < window_end:
                if key not in window_data[i]:
                    window_data[i][key] = 0
                window_data[i][key] += value
                break
    
    # For each window, get top k keys by total value
    result = []
    for i in range(count):
        # Convert dict to list of [key, total] pairs
        pairs = [[key, total] for key, total in window_data[i].items()]
        
        # Sort by total descending, then by key for stability
        # (though the problem says any order is fine for ties)
        pairs.sort(key=lambda x: (-x[1], x[0]))
        
        # Take top k
        top_k = pairs[:k]
        result.append(top_k)
    
    return result
