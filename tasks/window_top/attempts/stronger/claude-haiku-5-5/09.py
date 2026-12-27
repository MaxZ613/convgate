def solve(data):
    events = data.get("events", []) or []
    start = int(data["start"])
    width = int(data["width"])
    count = int(data["count"])
    k = int(data["k"])

    # Per-window accumulation of key totals.
    windows = [dict() for _ in range(count)]

    for ev in events:
        t = int(ev["t"])
        offset = t - start
        if offset < 0:
            continue
        idx = offset // width
        if idx >= count:
            continue
        key = ev["key"]
        val = int(ev["value"])
        w = windows[idx]
        w[key] = w.get(key, 0) + val

    result = []
    for w in windows:
        if not w:
            result.append([])
            continue
        items = sorted(w.items(), key=lambda kv: (-kv[1], kv[0]))
        result.append([[key, total] for key, total in items[:k]])
    return result
