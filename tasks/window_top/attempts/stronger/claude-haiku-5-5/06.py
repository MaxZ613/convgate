def solve(data):
    events = data.get("events", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    k = data["k"]

    # Per-window accumulation of totals keyed by event key.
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
        if not w:
            result.append([])
            continue
        # Sort by total descending; ties broken arbitrarily (allowed by spec).
        ranked = sorted(w.items(), key=lambda kv: kv[1], reverse=True)
        result.append([[key, int(total)] for key, total in ranked[:k]])

    return result
