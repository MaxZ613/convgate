def solve(data):
    events = data.get("events", []) or []
    start = int(data["start"])
    width = int(data["width"])
    count = int(data["count"])
    k = int(data["k"])

    result = []
    for i in range(count):
        lo = start + i * width
        hi = lo + width
        totals = {}
        for ev in events:
            t = int(ev["t"])
            if lo <= t < hi:
                key = ev["key"]
                totals[key] = totals.get(key, 0) + int(ev["value"])
        ranked = sorted(totals.items(), key=lambda kv: (-kv[1], str(kv[0])))
        result.append([[key, int(total)] for key, total in ranked[:k]])
    return result
