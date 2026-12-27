def solve(data):
    events = data["events"]
    start = data["start"]
    width = data["width"]
    count = data["count"]
    k = data["k"]

    windows = [dict() for _ in range(count)]

    for e in events:
        t = e["t"]
        if t < start:
            continue
        idx = (t - start) // width
        if idx < 0 or idx >= count:
            continue
        key = e["key"]
        val = e["value"]
        windows[idx][key] = windows[idx].get(key, 0) + val

    result = []
    for w in windows:
        items = list(w.items())
        items.sort(key=lambda x: -x[1])
        top = items[:k]
        result.append([[key, total] for key, total in top])

    return result
