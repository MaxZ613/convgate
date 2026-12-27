def solve(data):
    events = data.get("events", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    k = data["k"]

    # Per-window accumulation of totals per key.
    windows = [dict() for _ in range(count)]

    for ev in events:
        t = ev["t"]
        off = t - start
        if off < 0:
            continue
        idx = off // width
        if idx >= count:
            continue
        key = ev["key"]
        w = windows[idx]
        w[key] = w.get(key, 0) + ev["value"]

    result = []
    for w in windows:
        items = list(w.items())
        # Sort by total descending; ties broken by key for determinism.
        items.sort(key=lambda kv: (-kv[1], kv[0]))
        result.append([[key, int(total)] for key, total in items[:k]])

    return result
