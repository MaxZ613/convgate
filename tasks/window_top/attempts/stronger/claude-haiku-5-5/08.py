def solve(data):
    events = data.get("events", []) or []
    start = int(data["start"])
    width = int(data["width"])
    count = int(data["count"])
    k = int(data["k"])

    # Per-window accumulation: index -> {key: total}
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
        d = windows[idx]
        d[key] = d.get(key, 0) + val

    result = []
    for d in windows:
        if not d:
            result.append([])
            continue
        items = sorted(d.items(), key=lambda kv: (-kv[1], kv[0]))
        top = items[:k]
        result.append([[key, total] for key, total in top])
    return result
