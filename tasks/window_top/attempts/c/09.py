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
        windows.append((window_start, window_end, {}))
    
    # Process events
    for event in events:
        t = event["t"]
        key = event["key"]
        value = event["value"]
        
        # Find which window(s) this event belongs to
        for i in range(count):
            window_start, window_end, key_totals = windows[i]
            if window_start <= t < window_end:
                if key not in key_totals:
                    key_totals[key] = 0
                key_totals[key] += value
    
    # Build result
    result = []
    for window_start, window_end, key_totals in windows:
        if not key_totals:
            result.append([])
        else:
            # Sort by total (descending), then by key for stability
            sorted_items = sorted(key_totals.items(), key=lambda x: (-x[1], x[0]))
            # Take top k
            top_k = sorted_items[:k]
            # Format as list of [key, total] pairs
            window_result = [[key, total] for key, total in top_k]
            result.append(window_result)
    
    return result
