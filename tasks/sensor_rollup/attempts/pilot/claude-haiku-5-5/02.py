def solve(data):
    readings = data["readings"]
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]

    # 1. Resolve resent readings: highest 'received' per 'time'; ties keep the first.
    best = {}
    for r in readings:
        t = r["time"]
        if t not in best or r["received"] > best[t]["received"]:
            best[t] = r

    # 2. Drop suspect readings after selection, then bucket by interval.
    buckets = [[] for _ in range(count)]
    for r in best.values():
        if r["suspect"]:
            continue
        d = r["time"] - start
        if d <= 0:
            continue
        i = (d + width - 1) // width - 1
        if 0 <= i < count:
            buckets[i].append(r["value"])

    # 3. Interval values with fill logic.
    values = [None] * count
    counts = [0] * count
    real_values = []
    prev = None   # value of the interval just before the current one
    run = 0       # consecutive filled intervals so far
    for i in range(count):
        vals = buckets[i]
        if vals:
            vals.sort()
            v = vals[(len(vals) - 1) // 2]
            values[i] = v
            counts[i] = len(vals)
            real_values.append(v)
            prev = v
            run = 0
        else:
            run += 1
            if prev is not None and run <= max_fill:
                values[i] = prev
            else:
                values[i] = None
            prev = values[i]

    # 4. Alarm state.
    alarm_state = False
    alarms = [False] * count
    for i in range(count):
        v = values[i]
        if v is not None:
            if not alarm_state and v >= alarm_on:
                alarm_state = True
            elif alarm_state and v < alarm_off:
                alarm_state = False
        alarms[i] = alarm_state

    # 5. Summary over real (non-filled) interval values.
    summary = None
    n = len(real_values)
    if n > 0:
        real_values.sort()
        k = (percentile * n + 99) // 100
        summary = real_values[k - 1]

    intervals = []
    for i in range(count):
        intervals.append({
            "label": start + (i + 1) * width,
            "readings": counts[i],
            "value": values[i],
            "alarm": alarms[i],
        })

    return {"intervals": intervals, "summary": summary}
