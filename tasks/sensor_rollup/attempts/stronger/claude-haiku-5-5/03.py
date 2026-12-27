def solve(data):
    readings = data.get("readings", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]

    # Resent readings: keep highest `received` per `time`; ties -> first in list.
    best = {}
    for idx, r in enumerate(readings):
        t = r["time"]
        key = (r["received"], -idx)
        if t not in best or key > best[t][0]:
            best[t] = (key, r)

    selected = [entry[1] for entry in best.values()]
    # Remove suspect readings.
    selected = [r for r in selected if not r["suspect"]]

    # Bucket readings into intervals.
    buckets = [[] for _ in range(count)]
    for r in selected:
        t = r["time"]
        # Interval i covers (start + i*width, start + (i+1)*width]
        offset = t - start
        if offset <= 0:
            continue
        # smallest i such that t <= start + (i+1)*width  -> i = ceil(offset/width) - 1
        i = (offset + width - 1) // width - 1
        if 0 <= i < count:
            buckets[i].append(r["value"])

    # Compute values with median (lower middle for even).
    raw_values = []
    for b in buckets:
        if b:
            vals = sorted(b)
            n = len(vals)
            med = vals[(n - 1) // 2]
            raw_values.append(med)
        else:
            raw_values.append(None)

    # Apply fill rules.
    values = [None] * count
    run = 0  # consecutive filled intervals so far
    last_value = None
    for i in range(count):
        if raw_values[i] is not None:
            values[i] = raw_values[i]
            last_value = raw_values[i]
            run = 0
        else:
            if last_value is not None and run < max_fill:
                values[i] = last_value
                run += 1
            else:
                values[i] = None
                # once beyond fill limit, no further fills until next real reading
                run += 1

    # Alarm state.
    alarm = False
    alarms = [False] * count
    for i in range(count):
        v = values[i]
        if v is not None:
            if not alarm and v >= alarm_on:
                alarm = True
            elif alarm and v < alarm_off:
                alarm = False
        alarms[i] = alarm

    # Summary over intervals with a value that are not filled.
    summary_vals = [raw_values[i] for i in range(count) if raw_values[i] is not None]
    if summary_vals:
        summary_vals.sort()
        n = len(summary_vals)
        pos = -((-percentile * n) // 100)  # ceil
        if pos < 1:
            pos = 1
        summary = summary_vals[pos - 1]
    else:
        summary = None

    intervals = []
    for i in range(count):
        label = start + (i + 1) * width
        intervals.append({
            "label": label,
            "readings": len(buckets[i]),
            "value": values[i],
            "alarm": alarms[i],
        })

    return {"intervals": intervals, "summary": summary}
