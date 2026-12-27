def solve(data):
    events = data.get("events", []) or []
    start = int(data["start"])
    width = int(data["width"])
    count = int(data["count"])
    k = int(data["k"])

    # Bucket totals per window, per key.
    buckets = [dict() for _ in range(count)]
    for ev in events:
        t = int(ev["t"])
        offset = t - start
        if offset < 0:
            continue
        i = offset // width
        if i >= count:
            continue
        key = ev["key"]
        val = int(ev["value"])
        b = buckets[i]
        b[key] = b.get(key, 0) + val

    result = []
    for b in buckets:
        if not b:
            result.append([])
            continue
        # Sort by total descending; ties broken by key for determinism.
        items = sorted(b.items(), key=lambda kv: (-kv[1], kv[0]))
        result.append([[key, total] for key, total in items[:k]])
    return result
