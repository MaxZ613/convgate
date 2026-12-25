def solve(data):
    events = data.get("events", [])
    start = int(data["start"])
    width = int(data["width"])
    count = int(data["count"])
    k = int(data["k"])

    buckets = [dict() for _ in range(count)]
    for e in events:
        off = int(e["t"]) - start
        if off < 0:
            continue
        i = off // width
        if i >= count:
            continue
        d = buckets[i]
        key = e["key"]
        d[key] = d.get(key, 0) + int(e["value"])

    result = []
    for d in buckets:
        items = sorted(d.items(), key=lambda kv: (-kv[1], kv[0]))[:k]
        result.append([[key, total] for key, total in items])
    return result
