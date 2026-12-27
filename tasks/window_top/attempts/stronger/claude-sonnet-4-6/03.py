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
        
        # Determine which window this event falls in
        # Window i covers [start + i*width, start + (i+1)*width)
        offset = t - start
        # Python floor division handles negative offsets correctly
        i = offset // width
        
        if 0 <= i < count:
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
