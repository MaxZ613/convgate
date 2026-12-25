def solve(data):
    readings = data.get("readings", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]

    # Pick one reading per time: highest received, first in the list on ties.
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
        idx = (t - start + width - 1) // width - 1
        if 0 <= idx < count:
            buckets[idx].append(r["value"])

    values = [None] * count
    counts = [0] * count
    real = []
    last = None
    run = 0
    for i in range(count):
        b = buckets[i]
        counts[i] = len(b)
        if b:
            b.sort()
            v = b[(len(b) - 1) // 2]
            values[i] = v
            real.append(v)
            last = v
            run = 0
        else:
            run += 1
            if last is not None and run <= max_fill:
                values[i] = last
            else:
                values[i] = None
                # once beyond the limit, nothing is filled until a real reading appears
                if last is not None and run > max_fill:
                    pass
    # Note: filled values only propagate while run <= max_fill; beyond that, None.

    out = []
    state = False
    for i in range(count):
        v = values[i]
        if v is not None:
            if not state:
                if v >= alarm_on:
                    state = True
            else:
                if v < alarm_off:
                    state = False
        out.append({
            "label": start + (i + 1) * width,
            "readings": counts[i],
            "value": v,
            "alarm": state,
        })

    summary = None
    if real:
        real.sort()
        n = len(real)
        pos = (percentile * n + 99) // 100
        pos = max(1, min(n, pos))
        summary = real[pos - 1]

    return {"intervals": out, "summary": summary}
