def solve(data):
    readings = data["readings"]
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]

    # Keep one reading per time: highest 'received', ties -> first in list.
    best = {}
    for r in readings:
        t = r["time"]
        if t not in best or r["received"] > best[t]["received"]:
            best[t] = r

    # Remove suspect readings after selection, then bucket into intervals.
    buckets = [[] for _ in range(count)]
    for t, r in best.items():
        if r["suspect"]:
            continue
        d = t - start
        if d <= 0:
            continue
        i = (d - 1) // width
        if i >= count:
            continue
        buckets[i].append(r["value"])

    # Compute interval values with filling.
    values = [None] * count
    counts = [0] * count
    run = 0  # consecutive empty intervals ending at current index
    for i in range(count):
        if buckets[i]:
            vals = sorted(buckets[i])
            values[i] = vals[(len(vals) - 1) // 2]
            counts[i] = len(vals)
            run = 0
        else:
            run += 1
            prev = values[i - 1] if i > 0 else None
            if prev is not None and run <= max_fill:
                values[i] = prev
            else:
                values[i] = None
            counts[i] = 0

    # Alarm state.
    intervals = []
    alarm = False
    for i in range(count):
        v = values[i]
        if v is not None:
            if not alarm:
                if v >= alarm_on:
                    alarm = True
            else:
                if v < alarm_off:
                    alarm = False
        intervals.append({
            "label": start + (i + 1) * width,
            "readings": counts[i],
            "value": v,
            "alarm": alarm,
        })

    # Summary over intervals that have real readings.
    real = sorted(buckets[i] and values[i] for i in range(count) if buckets[i])
    if not real:
        summary = None
    else:
        n = len(real)
        p = (percentile * n + 99) // 100
        summary = real[p - 1]

    return {"intervals": intervals, "summary": summary}
