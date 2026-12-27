def solve(data):
    readings = data.get("readings", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]

    # Resend handling: per `time`, keep the reading with highest `received`;
    # ties on `received` go to the one appearing first in `readings`.
    best = {}
    for idx, r in enumerate(readings):
        t = r["time"]
        key = (r["received"], -idx)
        if t not in best or key > best[t][0]:
            best[t] = (key, r)

    # Remove suspect readings after selection.
    kept = [r for (_, r) in best.values() if not r["suspect"]]

    # Assign readings to intervals.
    # Interval i covers (start + i*width, start + (i+1)*width]; label = end time.
    buckets = [[] for _ in range(count)]
    for r in kept:
        t = r["time"]
        offset = t - start
        if offset <= 0:
            continue
        # Smallest i with t <= start + (i+1)*width  => i = ceil(offset/width) - 1
        i = (offset + width - 1) // width - 1
        if 0 <= i < count:
            buckets[i].append(r["value"])

    # Interval medians (lower median for even counts).
    raw_values = []
    counts = []
    for vals in buckets:
        counts.append(len(vals))
        if vals:
            s = sorted(vals)
            raw_values.append(s[(len(s) - 1) // 2])
        else:
            raw_values.append(None)

    # Fill empty intervals.
    values = [None] * count
    filled = [False] * count
    run = 0
    last_value = None
    for i in range(count):
        if raw_values[i] is not None:
            values[i] = raw_values[i]
            last_value = raw_values[i]
            run = 0
        else:
            if last_value is not None and run < max_fill:
                values[i] = last_value
                filled[i] = True
                run += 1
            else:
                values[i] = None
                filled[i] = False
                # Once a gap exceeds max_fill, no further fills until next real reading.
                run = max_fill + 1 if last_value is not None else run
                last_value = None if last_value is None else last_value
                # Keep last_value semantics: fills only from the interval just before.
                # Interval just before with no value means no fill is possible.
                last_value = None

    # Alarm state.
    alarm = False
    alarm_states = []
    for i in range(count):
        v = values[i]
        if v is not None:
            if not alarm and v >= alarm_on:
                alarm = True
            elif alarm and v < alarm_off:
                alarm = False
        alarm_states.append(alarm)

    # Summary over non-filled intervals that have a value.
    summary_vals = sorted(
        values[i] for i in range(count)
        if values[i] is not None and not filled[i] and counts[i] > 0
    )
    n = len(summary_vals)
    if n == 0:
        summary = None
    else:
        pos = -(-percentile * n // 100)  # ceil
        pos = max(1, min(n, pos))
        summary = summary_vals[pos - 1]

    intervals = []
    for i in range(count):
        intervals.append({
            "label": start + (i + 1) * width,
            "readings": counts[i],
            "value": values[i],
            "alarm": alarm_states[i],
        })

    return {"intervals": intervals, "summary": summary}
