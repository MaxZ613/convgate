def solve(data):
    readings = data.get("readings", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]

    # Resend resolution: per time, keep the highest received; ties -> first in input order.
    best = {}
    for idx, r in enumerate(readings):
        t = r["time"]
        key = (r["received"], -idx)
        if t not in best or key > best[t][0]:
            best[t] = (key, r)

    # Drop suspect readings after selection.
    chosen = [v[1] for v in best.values() if not v[1]["suspect"]]

    # Bucket readings into intervals. Interval i covers (start + i*width, start + (i+1)*width].
    buckets = [[] for _ in range(count)]
    for r in chosen:
        t = r["time"]
        d = t - start
        if d <= 0:
            continue
        # interval index i such that start + i*width < t <= start + (i+1)*width
        i = (d - 1) // width
        if 0 <= i < count:
            buckets[i].append(r["value"])

    def median(vals):
        s = sorted(vals)
        n = len(s)
        return s[(n - 1) // 2]

    values = [None] * count
    nread = [0] * count
    for i in range(count):
        nread[i] = len(buckets[i])
        if buckets[i]:
            values[i] = median(buckets[i])

    # Fill empty intervals from the previous interval, up to max_fill in a row.
    last_val = None
    run = 0  # consecutive filled intervals so far
    for i in range(count):
        if nread[i] > 0:
            last_val = values[i]
            run = 0
            continue
        # empty interval
        if last_val is not None and run < max_fill:
            values[i] = last_val
            run += 1
        else:
            values[i] = None
            # once fill limit exceeded or no prior value, later empties stay None
            # until the next interval with readings (handled by the branch above resetting last_val)
            if last_val is not None:
                last_val = None
            run = 0

    # Alarm state machine.
    alarm = False
    alarm_flags = []
    for i in range(count):
        v = values[i]
        if v is not None:
            if not alarm and v >= alarm_on:
                alarm = True
            elif alarm and v < alarm_off:
                alarm = False
        alarm_flags.append(alarm)

    intervals = []
    for i in range(count):
        intervals.append({
            "label": start + (i + 1) * width,
            "readings": nread[i],
            "value": values[i],
            "alarm": alarm_flags[i],
        })

    # Summary over intervals with real (non-filled) readings.
    real_vals = [values[i] for i in range(count) if nread[i] > 0]
    if real_vals:
        s = sorted(real_vals)
        n = len(s)
        pos = -(-percentile * n // 100)  # ceil
        if pos < 1:
            pos = 1
        summary = s[pos - 1]
    else:
        summary = None

    return {"intervals": intervals, "summary": summary}
