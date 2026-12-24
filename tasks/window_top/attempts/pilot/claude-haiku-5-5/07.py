def solve(data):
    events = data.get("events", [])
    start = int(data["start"])
    width = int(data["width"])
    count = int(data["count"])
    k = int(data["k"])

    # One dictionary of per-key totals for each window.
    buckets = [dict() for _ in range(count)]

    for e in events:
        d = int(e["t"]) - start
        if d < 0:
            continue
        i = d // width
        if i >= count:
            continue
        key = e["key"]
        b = buckets[i]
        b[key] = b.get(key, 0) + int(e["value"])

    result = []
    for b in buckets:
        # Largest totals first; ties broken by key for determinism.
        items = sorted(b.items(), key=lambda kv: (-kv[1], kv[0]))[:k]
        result.append([[key, total] for key, total in items])

    return result
