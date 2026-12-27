def solve(data):
    readings = data.get("readings", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]

    # Resend handling: per time, keep the reading with highest received;
    # ties broken by first occurrence in the list.
    best = {}
    for idx, r in enumerate(readings):
        t = r["time"]
        key = (r["received"], -idx)
        if t not in best or key > best[t][0]:
            best[t] = (key, r)

    selected = [entry[1] for entry in best.values()]
    # Remove suspect readings after selection.
    selected = [r for r in selected if not r["suspect"]]

    # Assign readings to intervals.
    # Interval i covers (start + i*width, start + (i+1)*width]; label = end time.
    buckets = [[] for _ in range(count)]
    for r in selected:
        t = r["time"]
        offset = t - start
        if offset <= 0:
            continue
        # smallest i with t <= start + (i+1)*width  ->  i = ceil(offset/width) - 1
        i = (offset + width - 1) // width - 1
        if 0 <= i < count:
            buckets[i].append(r["value"])

    def median(vals):
        s = sorted(vals)
        n = len(s)
        return s[(n - 1) // 2]

    values = [None] * count
    counts = [0] * count
    for i in range(count):
        counts[i] = len(buckets[i])
        if buckets[i]:
            values[i] = median(buckets[i])

    # Fill empty intervals.
    filled = [False] * count
    last_value = None
    run = 0  # consecutive filled intervals so far
    for i in range(count):
        if counts[i] > 0:
            last_value = values[i]
            run = 0
        else:
            if last_value is not None and run < max_fill:
                values[i] = last_value
                filled[i] = True
                run += 1
            else:
                values[i] = None
                run = run + 1 if False else run  # no value; run only meaningful when filling
                # once beyond fill limit, remain without value until next real reading
                # (last_value stays None semantics handled by setting it None)
                last_value = None if run >= max_fill else last_value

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

    # Summary over values from intervals not filled and having a value.
    summary_vals = [values[i] for i in range(count)
                    if values[i] is not None and not filled[i]]
    summary = None
    if summary_vals:
        s = sorted(summary_vals)
        n = len(s)
        # position = ceil(percentile * n / 100), 1-based
        pos = -(-percentile * n // 100)
        pos = max(1, min(n, pos))
        summary = s[pos - 1]

    intervals = []
    for i in range(count):
        intervals.append({
            "label": start + (i + 1) * width,
            "readings": counts[i],
            "value": values[i],
            "alarm": alarms[i],
        })

    return {"intervals": intervals, "summary": summary}
