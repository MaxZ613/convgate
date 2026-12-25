def solve(data):
    readings = data.get("readings", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]

    # 1. Resent readings: highest 'received' per time; ties -> earliest in list.
    best = {}
    for r in readings:
        t = r["time"]
        if t not in best or r["received"] > best[t]["received"]:
            best[t] = r

    # 2. Remove suspect readings after selection.
    kept = [r for r in best.values() if not r["suspect"]]

    # 3. Bin into intervals (begin, end].
    buckets = [[] for _ in range(count)]
    end_all = start + count * width
    for r in kept:
        t = r["time"]
        if start < t <= end_all:
            i = (t - start - 1) // width
            buckets[i].append(r["value"])

    # 4. Interval values with filling.
    vals = [None] * count
    real = [False] * count
    counts = [0] * count
    prev = None
    run = 0
    for i in range(count):
        b = buckets[i]
        if b:
            b.sort()
            vals[i] = b[(len(b) - 1) // 2]
            real[i] = True
            counts[i] = len(b)
            prev = vals[i]
            run = 0
        else:
            run += 1
            if prev is not None and run <= max_fill:
                vals[i] = prev
            else:
                vals[i] = None

    # 5. Alarm states.
    intervals = []
    alarm = False
    for i in range(count):
        v = vals[i]
        if v is not None:
            if not alarm and v >= alarm_on:
                alarm = True
            elif alarm and v < alarm_off:
                alarm = False
        intervals.append({
            "label": start + (i + 1) * width,
            "readings": counts[i],
            "value": v,
            "alarm": alarm,
        })

    # Summary over intervals with real readings.
    real_vals = sorted(vals[i] for i in range(count) if real[i])
    n = len(real_vals)
    if n == 0:
        summary = None
    else:
        p = (percentile * n + 99) // 100
        summary = real_vals[p - 1]

    return {"intervals": intervals, "summary": summary}
