def solve(data):
    events = data.get("events", []) or []
    start = int(data["start"])
    width = int(data["width"])
    count = int(data["count"])
    k = int(data["k"])

    # One totals dictionary per window, built fresh on every call.
    windows = [dict() for _ in range(count)]

    for ev in events:
        t = int(ev["t"])
        offset = t - start
        # Floor division handles negative offsets correctly.
        idx = offset // width
        if 0 <= idx < count:
            key = ev["key"]
            v = int(ev["value"])
            d = windows[idx]
            d[key] = d.get(key, 0) + v

    result = []
    for d in windows:
        # Sort by total descending; break ties by key for determinism.
        ranked = sorted(d.items(), key=lambda kv: (-kv[1], kv[0]))
        result.append([[key, int(total)] for key, total in ranked[:k]])

    return result
