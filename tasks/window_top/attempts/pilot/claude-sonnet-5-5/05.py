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
            key = e["key"]
            v = e["value"]
            d = sums[idx]
            d[key] = d.get(key, 0) + v

    result = []
    for d in sums:
        items = sorted(d.items(), key=lambda kv: (-kv[1], kv[0]))
        out = []
        for key, total in items[:k]:
            if isinstance(total, float) and total == int(total):
                total = int(total)
            out.append([key, total])
        result.append(out)
    return result
