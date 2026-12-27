def solve(data):
    events = data["events"]
    start = data["start"]
    width = data["width"]
    count = data["count"]
    k = data["k"]
    
    windows = [dict() for _ in range(count)]
    
    for ev in events:
        t = ev["t"]
        key = ev["key"]
        value = ev["value"]
        
        if t < start:
            continue
        idx = (t - start) // width
        if idx < 0 or idx >= count:
            continue
        
        d = windows[idx]
        d[key] = d.get(key, 0) + value
    
    result = []
    for d in windows:
        items = sorted(d.items(), key=lambda x: -x[1])
        top = items[:k]
        result.append([[key, total] for key, total in top])
    
    return result
