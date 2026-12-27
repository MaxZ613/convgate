def solve(data):
    events = data["events"]
    start = data["start"]
    width = data["width"]
    count = data["count"]
    k = data["k"]
    
    # Initialize count windows
    windows = [{} for _ in range(count)]
    
    for event in events:
        t = event["t"]
        key = event["key"]
        value = event["value"]
        
        # Determine which window this event belongs to
        offset = t - start
        if width > 0:
            window_idx = offset // width
        else:
            continue
        
        # Check if it falls within [start + i*width, start + (i+1)*width)
        if 0 <= window_idx < count:
            if key not in windows[window_idx]:
                windows[window_idx][key] = 0
            windows[window_idx][key] += value
    
    result = []
    for i in range(count):
        window = windows[i]
        if not window:
            result.append([])
        else:
            # Sort by total descending, take top k
            sorted_keys = sorted(window.items(), key=lambda x: -x[1])
            top_k = sorted_keys[:k]
            result.append([[key, total] for key, total in top_k])
    
    return result
