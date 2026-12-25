def solve(data):
    readings = data.get("readings", []) or []
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]

    # 1. Keep, per time, the reading with highest received (first one on ties).
    best = {}
    for r in readings:
        t = r["time"]
        if t not in best or r["received"] > best[t]["received"]:
            best[t] = r

    # 2. Remove suspect readings after selection.
    kept = [r for r in best.values() if not r["suspect"]]

    # 3. Bucket readings into intervals.
    buckets = [[] for _ in range(count)]
    end_total = start + count * width
    for r in kept:
        t = r["time"]
        if start < t <= end_total:
            idx = (t - start - 1) // width
            buckets[idx].append(r["value"])

    # 4. Compute values with filling.
    values = [None] * count
    nread = [0] * count
    run = 0  # length of current run of empty intervals
    for i in range(count):
        vals = buckets[i]
        if vals:
            vals.sort()
            values[i] = vals[(len(vals) - 1) // 2]
            nread[i] = len(vals)
            run = 0
        else:
            run += 1
            if run <= max_fill and i > 0 and values[i - 1] is not None:
                values[i] = values[i - 1]
            else:
                values[i] = None
            nread[i] = 0

    # 5. Alarm.
    alarm = False
    alarms = [False] * count
    for i in range(count):
        v = values[i]
        if v is not None:
            if not alarm:
                if v >= alarm_on:
                    alarm = True
            else:
                if v < alarm_off:
                    alarm = False
        alarms[i] = alarm

    # Summary over intervals with real readings.
    real = sorted(values[i] for i in range(count) if nread[i] > 0)
    n = len(real)
    if n == 0:
        summary = None
    else:
        p = (percentile * n + 99) // 100
        summary = real[p - 1]

    intervals = []
    for i in range(count):
        intervals.append({
            "label": start + (i + 1) * width,
            "readings": nread[i],
            "value": values[i],
            "alarm": alarms[i],
        })

    return {"intervals": intervals, "summary": summary}
