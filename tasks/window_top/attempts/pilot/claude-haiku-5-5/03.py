def solve(data):
    events = data.get("events", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    k = data["k"]

    sums = [dict() for _ in range(count)]
    for ev in events:
        t = ev["t"]
        idx = (t - start) // width
        if 0 <= idx < count:
            key = ev["key"]
            d = sums[idx]
            d[key] = d.get(key, 0) + ev["value"]

    result = []
    for d in sums:
        items = sorted(d.items(), key=lambda kv: (-kv[1], kv[0]))
        result.append([[key, int(total)] for key, total in items[:k]])
    return result
