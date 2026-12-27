def solve(data):
    events = data.get("events", []) or []
    start = int(data["start"])
    width = int(data["width"])
    count = int(data["count"])
    k = int(data["k"])

    # Per-window accumulation of totals per key.
    windows = [dict() for _ in range(count)]

    for ev in events:
        t = int(ev["t"])
        if width <= 0:
            continue
        offset = t - start
        # Window index: floor division works correctly for negatives too,
        # but out-of-range windows are ignored.
        idx = offset // width
        if 0 <= idx < count:
            key = ev["key"]
            val = int(ev["value"])
            d = windows[idx]
            d[key] = d.get(key, 0) + val

    result = []
    for d in windows:
        if not d or k <= 0:
            result.append([])
            continue
        # Sort by total descending; ties broken arbitrarily (allowed).
        items = sorted(d.items(), key=lambda kv: kv[1], reverse=True)
        result.append([[key, total] for key, total in items[:k]])

    return result
