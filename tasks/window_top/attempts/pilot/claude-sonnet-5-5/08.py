def solve(data):
    events = data.get("events", []) or []
    start = data["start"]
    width = data["width"]
    count = data["count"]
    k = data["k"]

    windows = [dict() for _ in range(count)]
    for e in events:
        t = e["t"]
        idx = (t - start) // width
        if 0 <= idx < count:
            key = e["key"]
            v = e["value"]
            if isinstance(v, float) and v.is_integer():
                v = int(v)
            d = windows[idx]
            d[key] = d.get(key, 0) + v

    result = []
    for d in windows:
        items = sorted(d.items(), key=lambda kv: -kv[1])[:k]
        result.append([[key, total] for key, total in items])
    return result
