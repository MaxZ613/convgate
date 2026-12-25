def solve(data):
    events = data.get("events", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    k = data["k"]

    windows = [dict() for _ in range(count)]
    for ev in events:
        t = ev["t"]
        off = t - start
        i = off // width  # floor division, correct for negatives
        if 0 <= i < count:
            key = ev["key"]
            d = windows[i]
            d[key] = d.get(key, 0) + ev["value"]

    result = []
    for d in windows:
        items = sorted(d.items(), key=lambda kv: (-kv[1], kv[0]))
        result.append([[key, int(total)] for key, total in items[:k]])
    return result
