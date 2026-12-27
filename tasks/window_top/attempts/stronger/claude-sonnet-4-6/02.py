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
        # Window i covers [start + i*width, start + (i+1)*width)
        offset = t - start
        if width > 0:
            i = offset // width
        else:
            continue
        
        # Check if i is valid
        if 0 <= i < count:
            # Check exact bounds
            window_start = start + i * width
            window_end = start + (i + 1) * width
            if window_start <= t < window_end:
                if key not in windows[i]:
                    windows[i][key] = 0
                windows[i][key] += value
    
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
