def solve(data):
    events = data["events"]
    start = data["start"]
    width = data["width"]
    count = data["count"]
    k = data["k"]
    
    windows = [dict() for _ in range(count)]
    
    end = start + count * width
    
    for ev in events:
        t = ev["t"]
        key = ev["key"]
        value = ev["value"]
        if t < start or t >= end:
            continue
        idx = (t - start) // width
        d = windows[idx]
        d[key] = d.get(key, 0) + value
    
    result = []
    for d in windows:
        items = list(d.items())
        items.sort(key=lambda x: -x[1])
        top = items[:k]
        result.append([[key, total] for key, total in top])
    
    return result
