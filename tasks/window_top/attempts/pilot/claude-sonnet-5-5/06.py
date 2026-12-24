def solve(data):
    events = data.get("events", []) or []
    start = data["start"]
    width = data["width"]
    count = data["count"]
    k = data["k"]
    wins = [dict() for _ in range(count)]
    for e in events:
        idx = (e["t"] - start) // width
        if 0 <= idx < count:
            d = wins[idx]
            key = e["key"]
            d[key] = d.get(key, 0) + e["value"]
    out = []
    for d in wins:
        items = sorted(d.items(), key=lambda kv: (-kv[1], kv[0]))[:k]
        out.append([[key, int(tot)] for key, tot in items])
    return out
