def solve(data):
    events = data.get("events", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    k = data["k"]

    # Per-window accumulation of totals per key
    windows = [dict() for _ in range(count)]
    end = start + count * width

    for ev in events:
        t = ev["t"]
        if t < start or t >= end:
            continue
        idx = (t - start) // width
        key = ev["key"]
        w = windows[idx]
        w[key] = w.get(key, 0) + ev["value"]

    result = []
    for w in windows:
        # Sort by total descending, then key ascending for determinism
        items = sorted(w.items(), key=lambda kv: (-kv[1], kv[0]))
        result.append([[key, int(total)] for key, total in items[:k]])
    return result
