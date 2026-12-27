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
        if t < start or t >= end:
            continue
        idx = (t - start) // width
        key = ev["key"]
        val = ev["value"]
        d = windows[idx]
        d[key] = d.get(key, 0) + val
    
    result = []
    for d in windows:
        items = list(d.items())
        items.sort(key=lambda x: -x[1])
        top = items[:k]
        result.append([[key, total] for key, total in top])
    
    return result
