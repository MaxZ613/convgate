def solve(data):
    readings = data["readings"]
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    p = data["percentile"]
    a_on = data["alarm_on"]
    a_off = data["alarm_off"]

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

    intervals = []
    real_values = []
    prev_val = None
    run = 0
    alarm = False
    for i in range(count):
        vals = sorted(buckets[i])
        n = len(vals)
        if n:
            v = vals[(n - 1) // 2]
            real_values.append(v)
            run = 0
        else:
            if prev_val is not None and run < max_fill:
                v = prev_val
                run += 1
            else:
                v = None
                run = max_fill + 1  # stay unfilled until next reading
        prev_val = v
        if v is not None:
            if v >= a_on:
                alarm = True
            elif alarm and v < a_off:
                alarm = False
        intervals.append({
            "label": start + (i + 1) * width,
            "readings": n,
            "value": v,
            "alarm": alarm,
        })

    summary = None
    if real_values:
        real_values.sort()
        m = len(real_values)
        pos = (p * m + 99) // 100
        pos = max(1, min(m, pos))
        summary = real_values[pos - 1]

    return {"intervals": intervals, "summary": summary}
