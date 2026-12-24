def solve(data):
    events = data.get("events", [])
    start = int(data["start"])
    width = int(data["width"])
    count = int(data["count"])
    k = int(data["k"])

    buckets = [dict() for _ in range(count)]
    end = start + count * width

    for ev in events:
        t = int(ev["t"])
        if t < start or t >= end:
            continue
        idx = (t - start) // width
        key = ev["key"]
        val = int(ev["value"])
        d = buckets[idx]
        d[key] = d.get(key, 0) + val

    result = []
    for d in buckets:
        if not d:
            result.append([])
            continue
        items = sorted(d.items(), key=lambda kv: (-kv[1], kv[0]))
        result.append([[key, total] for key, total in items[:k]])
    return result
