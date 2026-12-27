def solve(data):
    events = data.get("events", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    k = data["k"]

    # Per-window accumulation of key totals.
    windows = [dict() for _ in range(count)]

    for ev in events:
        t = ev["t"]
        offset = t - start
        if offset < 0:
            continue
        i = offset // width
        if i >= count:
            continue
        key = ev["key"]
        w = windows[i]
        w[key] = w.get(key, 0) + ev["value"]

    result = []
    for w in windows:
        items = [[key, total] for key, total in w.items()]
        # Largest totals first; ties broken by key for determinism.
        items.sort(key=lambda p: (-p[1], p[0]))
        result.append(items[:k])
    return result
