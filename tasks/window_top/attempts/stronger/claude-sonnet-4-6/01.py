def solve(data):
    events = data["events"]
    start = data["start"]
    width = data["width"]
    count = data["count"]
    k = data["k"]
    
    # Initialize count windows, each as a dict of key -> total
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
        
        # Check if i is a valid window index
        if 0 <= i < count:
            # Also verify t is actually in the window (handle edge cases)
            win_start = start + i * width
            win_end = win_start + width
            if win_start <= t < win_end:
                if key in windows[i]:
                    windows[i][key] += value
                else:
                    windows[i][key] = value
    
    result = []
    for i in range(count):
        window_dict = windows[i]
        if not window_dict:
            result.append([])
        else:
            # Sort by total descending, take top k
            sorted_items = sorted(window_dict.items(), key=lambda x: -x[1])
            top_k = sorted_items[:k]
            result.append([[key, total] for key, total in top_k])
    
    return result
