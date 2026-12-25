def solve(data):
    readings = data["readings"]
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    p = data["percentile"]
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
        if t <= start:
            continue
        idx = (t - start - 1) // width
        if idx < count:
            buckets[idx].append(r["value"])

    intervals = []
    real_values = []
    prev = None
    run = 0
    alarm = False
    for i in range(count):
        vals = buckets[i]
        n = len(vals)
        if n:
            vals.sort()
            v = vals[(n - 1) // 2]
            real_values.append(v)
            prev = v
            run = 0
        else:
            if prev is not None and run < max_fill:
                v = prev
                run += 1
            else:
                v = None
                prev = None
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
        n = len(real_values)
        pos = (p * n + 99) // 100
        if pos < 1:
            pos = 1
        summary = real_values[pos - 1]

    return {"intervals": intervals, "summary": summary}
