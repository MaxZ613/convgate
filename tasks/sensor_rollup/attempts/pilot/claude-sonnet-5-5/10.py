def solve(data):
    readings = data.get("readings", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    p = data["percentile"]
    on_lim = data["alarm_on"]
    off_lim = data["alarm_off"]

    # Keep one reading per time: highest received, first in the list on ties.
    best = {}
    for r in readings:
        t = r["time"]
        if t not in best or r["received"] > best[t]["received"]:
            best[t] = r

    buckets = [[] for _ in range(count)]
    for t, r in best.items():
        if r["suspect"]:
            continue
        d = t - start
        if d <= 0:
            continue
        idx = (d + width - 1) // width - 1
        if 0 <= idx < count:
            buckets[idx].append(r["value"])

    values = []
    own = []  # values of intervals that have readings
    prev = None
    run = 0
    for b in buckets:
        if b:
            b.sort()
            v = b[(len(b) - 1) // 2]
            own.append(v)
            run = 0
            prev = v
            values.append(v)
        else:
            if prev is not None and run < max_fill:
                run += 1
                values.append(prev)
            else:
                run += 1
                prev = None
                values.append(None)

    out = []
    alarm = False
    for i in range(count):
        v = values[i]
        if v is not None:
            if not alarm:
                if v >= on_lim:
                    alarm = True
            else:
                if v < off_lim:
                    alarm = False
        out.append({
            "label": start + (i + 1) * width,
            "readings": len(buckets[i]),
            "value": v,
            "alarm": alarm,
        })

    summary = None
    if own:
        own.sort()
        n = len(own)
        pos = (p * n + 99) // 100
        pos = max(1, min(n, pos))
        summary = own[pos - 1]

    return {"intervals": out, "summary": summary}
