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
        # Sort by total descending; ties may come in any order.
        items = sorted(w.items(), key=lambda kv: kv[1], reverse=True)
        result.append([[key, total] for key, total in items[:k]])
    return result
