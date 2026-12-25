def solve(data):
    readings = data.get("readings", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    p = data["percentile"]
    on = data["alarm_on"]
    off = data["alarm_off"]

    # Keep one reading per time: highest received, earliest in the list on ties.
    best = {}
    for r in readings:
        t = r["time"]
        if t not in best or r["received"] > best[t]["received"]:
            best[t] = r

    buckets = [[] for _ in range(count)]
    for t, r in best.items():
        if r["suspect"]:
            continue
        if t <= start:
            continue
        idx = (t - start - 1) // width
        if idx >= count:
            continue
        buckets[idx].append(r["value"])

    vals = []     # value per interval (None if none)
    counts = []
    real = []     # values from intervals that have readings
    prev = None
    run = 0
    for i in range(count):
        b = buckets[i]
        counts.append(len(b))
        if b:
            b.sort()
            v = b[(len(b) - 1) // 2]
            real.append(v)
            run = 0
        else:
            if prev is not None and run < max_fill:
                v = prev
                run += 1
            else:
                v = None
                run = max_fill + 1  # stay unfilled until next reading
        vals.append(v)
        prev = v

    intervals = []
    state = False
    for i in range(count):
        v = vals[i]
        if v is not None:
            if v >= on:
                state = True
            elif state and v < off:
                state = False
        intervals.append({
            "label": start + (i + 1) * width,
            "readings": counts[i],
            "value": v,
            "alarm": state,
        })

    summary = None
    if real:
        real.sort()
        n = len(real)
        pos = (p * n + 99) // 100
        pos = max(1, min(n, pos))
        summary = real[pos - 1]

    return {"intervals": intervals, "summary": summary}
