def solve(data):
    events = data.get("events", []) or []
    start = data["start"]
    width = data["width"]
    count = data["count"]
    k = data["k"]

    def norm(x):
        if isinstance(x, float) and x == int(x):
            return int(x)
        return x

    start = norm(start)
    width = norm(width)
    windows = [dict() for _ in range(count)]
    for e in events:
        t = norm(e["t"])
        idx = (t - start) // width
        if 0 <= idx < count:
            d = windows[idx]
            key = e["key"]
            d[key] = d.get(key, 0) + norm(e["value"])

    result = []
    for d in windows:
        items = sorted(d.items(), key=lambda kv: -kv[1])[:k]
        result.append([[key, norm(total)] for key, total in items])
    return result
