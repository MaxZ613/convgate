def solve(data):
    events = data.get("events", []) or []
    start = data["start"]
    width = data["width"]
    count = data["count"]
    k = data["k"]

    sums = [dict() for _ in range(count)]
    for e in events:
        t = e["t"]
        idx = (t - start) // width
        if 0 <= idx < count:
            d = sums[idx]
            key = e["key"]
            d[key] = d.get(key, 0) + e["value"]

    result = []
    for d in sums:
        items = sorted(d.items(), key=lambda kv: (-kv[1], kv[0]))
        result.append([[key, total] for key, total in items[:k]])
    return result
