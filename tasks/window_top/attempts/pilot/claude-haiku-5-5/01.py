def solve(data):
    events = data.get("events", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    k = data["k"]

    # Per-window accumulation: windows[i][key] = total
    windows = [dict() for _ in range(count)]
    end = start + count * width

    for ev in events:
        t = ev["t"]
        if t < start or t >= end:
            continue
        i = (t - start) // width
        key = ev["key"]
        v = ev["value"]
        d = windows[i]
        d[key] = d.get(key, 0) + v

    result = []
    for d in windows:
        items = sorted(d.items(), key=lambda kv: (-kv[1], kv[0]))
        result.append([[key, int(total)] for key, total in items[:k]])
    return result
