def solve(data):
    events = data["events"]
    start = data["start"]
    width = data["width"]
    count = data["count"]
    k = data["k"]
    
    # Create windows
    windows = [dict() for _ in range(count)]
    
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
        if window_index >= count:
            continue
        
        # Add to the appropriate window
        if key not in windows[window_index]:
            windows[window_index][key] = 0
        windows[window_index][key] += value
    
    # Format output
    result = []
    for window_dict in windows:
        if not window_dict:
            result.append([])
        else:
            # Sort by value (descending), then by key for stability
            sorted_items = sorted(window_dict.items(), key=lambda x: (-x[1], x[0]))
            # Take top k
            top_k = sorted_items[:k]
            # Format as list of [key, total] pairs
            result.append([[key, total] for key, total in top_k])
    
    return result
