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

    # Remove suspect readings after selection.
    selected = [entry[1] for entry in best.values() if not entry[1]["suspect"]]

    # Assign readings to intervals.
    buckets = [[] for _ in range(count)]
    for r in selected:
        t = r["time"]
        # Interval i covers (start + i*width, start + (i+1)*width]
        offset = t - start
        if offset <= 0:
            continue
        # smallest i with t <= start + (i+1)*width  -> i = ceil(offset/width) - 1
        i = (offset + width - 1) // width - 1
        if 0 <= i < count:
            buckets[i].append(r["value"])

    # Compute median per interval (lower middle for even counts).
    raw_values = []
    counts = []
    for b in buckets:
        counts.append(len(b))
        if b:
            s = sorted(b)
            raw_values.append(s[(len(s) - 1) // 2])
        else:
            raw_values.append(None)

    # Filling.
    values = [None] * count
    filled = [False] * count
    run = 0  # consecutive filled intervals so far
    prev_value = None  # value of previous interval (after filling)
    for i in range(count):
        if counts[i] > 0:
            values[i] = raw_values[i]
            run = 0
            prev_value = values[i]
        else:
            if prev_value is not None and run < max_fill:
                run += 1
                values[i] = prev_value
                filled[i] = True
                # prev_value stays the same
            else:
                run = max_fill  # no longer fillable until next real reading
                values[i] = None
                prev_value = None
                run_reset = True
                # keep run >= max_fill so subsequent empties stay None
                run = max_fill
                prev_value = None

    # Alarm.
    alarms = [False] * count
    state = False
    for i in range(count):
        v = values[i]
        if v is not None:
            if not state and v >= alarm_on:
                state = True
            elif state and v < alarm_off:
                state = False
        alarms[i] = state

    intervals = []
    for i in range(count):
        intervals.append({
            "label": start + (i + 1) * width,
            "readings": counts[i],
            "value": values[i],
            "alarm": alarms[i],
        })

    # Summary over non-filled intervals with a value.
    summary_vals = sorted(
        values[i] for i in range(count)
        if values[i] is not None and not filled[i] and counts[i] > 0
    )
    n = len(summary_vals)
    if n == 0:
        summary = None
    else:
        pos = -((-percentile * n) // 100)  # ceil
        pos = max(1, min(n, pos))
        summary = summary_vals[pos - 1]

    return {"intervals": intervals, "summary": summary}
