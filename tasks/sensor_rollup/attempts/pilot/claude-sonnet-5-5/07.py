def solve(data):
    readings = data.get("readings", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    pct = data["percentile"]
    a_on = data["alarm_on"]
    a_off = data["alarm_off"]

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
        idx = (d - 1) // width
        if idx >= count:
            continue
        buckets[idx].append(r["value"])

    values = [None] * count
    counts = [0] * count
    real_vals = []
    run = 0
    for i in range(count):
        b = buckets[i]
        counts[i] = len(b)
        if b:
            b.sort()
            v = b[(len(b) - 1) // 2]
            values[i] = v
            real_vals.append(v)
            run = 0
        else:
            if i > 0 and values[i - 1] is not None and run < max_fill:
                values[i] = values[i - 1]
                run += 1
            else:
                values[i] = None
                run += 1  # stays beyond the limit until the next interval with readings

    out = []
    state = False
    for i in range(count):
        v = values[i]
        if v is not None:
            if not state:
                if v >= a_on:
                    state = True
            else:
                if v < a_off:
                    state = False
        out.append({
            "label": start + (i + 1) * width,
            "readings": counts[i],
            "value": v,
            "alarm": state,
        })

    summary = None
    if real_vals:
        real_vals.sort()
        n = len(real_vals)
        pos = (pct * n + 99) // 100
        summary = real_vals[pos - 1]

    return {"intervals": out, "summary": summary}
