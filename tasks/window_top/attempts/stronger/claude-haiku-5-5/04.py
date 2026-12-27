def solve(data):
    events = data.get("events", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    k = data["k"]

    # Bucket totals per window: window index -> {key: total}
    buckets = [dict() for _ in range(count)]
    for ev in events:
        t = ev["t"]
        offset = t - start
        if offset < 0:
            continue
        idx = offset // width
        if idx >= count:
            continue
        key = ev["key"]
        val = ev["value"]
        b = buckets[idx]
        b[key] = b.get(key, 0) + val

    result = []
    for b in buckets:
        if not b:
            result.append([])
            continue
        # Sort by total descending; ties in any order are acceptable.
        ranked = sorted(b.items(), key=lambda kv: kv[1], reverse=True)
        result.append([[key, int(total)] for key, total in ranked[:k]])
    return result
