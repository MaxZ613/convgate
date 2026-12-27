def solve(data):
    readings = data.get("readings", []) or []
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]

    # Resent readings: for each time, keep the one with highest received;
    # ties on received go to the one appearing first in the list.
    best = {}
    for idx, r in enumerate(readings):
        t = r["time"]
        key = (r["received"], -idx)
        if t not in best or key > best[t][0]:
            best[t] = (key, r)

    # Remove suspect readings after selection.
    selected = [entry[1] for entry in best.values() if not entry[1]["suspect"]]

    # Bucket readings into intervals. Interval i covers (start+i*width, start+(i+1)*width].
    buckets = [[] for _ in range(count)]
    for r in selected:
        t = r["time"]
        diff = t - start
        if diff <= 0:
            continue
        # index i such that start + i*width < t <= start + (i+1)*width
        i = (diff - 1) // width
        if 0 <= i < count:
            buckets[i].append(r["value"])

    intervals = []
    values = []  # per interval: int or None
    readings_counts = []
    prev_value = None
    fill_run = 0
    for i in range(count):
        vals = buckets[i]
        label = start + (i + 1) * width
        if vals:
            vals.sort()
            n = len(vals)
            median = vals[(n - 1) // 2]
            value = median
            fill_run = 0
            prev_value = value
            n_read = n
        else:
            n_read = 0
            if prev_value is not None and fill_run < max_fill:
                value = prev_value
                fill_run += 1
            else:
                value = None
                # once fill is exhausted or no prior value, stop carrying
                if prev_value is not None:
                    fill_run += 1
                    # keep prev_value for the gap-breaking semantics below
                    prev_value_exhausted = True
        values.append(value)
        readings_counts.append(n_read)
        intervals.append((label, n_read, value))

    # Fix up: after fill run is exhausted, values must be None until next real reading.
    # Recompute cleanly to respect the rule precisely.
    values = []
    prev_real = None
    run = 0
    for i in range(count):
        vals = buckets[i]
        if vals:
            vals_sorted = sorted(vals)
            n = len(vals_sorted)
            values.append(vals_sorted[(n - 1) // 2])
            prev_real = values[-1]
            run = 0
        else:
            if prev_real is not None and run < max_fill:
                values.append(prev_real)
                run += 1
            else:
                values.append(None)

    # Alarm.
    alarm_state = False
    alarms = []
    for i in range(count):
        v = values[i]
        if v is not None:
            if not alarm_state and v >= alarm_on:
                alarm_state = True
            elif alarm_state and v < alarm_off:
                alarm_state = False
        alarms.append(alarm_state)

    out_intervals = []
    for i in range(count):
        label = start + (i + 1) * width
        out_intervals.append({
            "label": label,
            "readings": len(buckets[i]),
            "value": values[i],
            "alarm": alarms[i],
        })

    # Summary: percentile over non-filled intervals with readings.
    real_vals = sorted(buckets[i] and None or None for i in range(0))  # placeholder, replaced below
    real_vals = []
    for i in range(count):
        if buckets[i]:
            s = sorted(buckets[i])
            real_vals.append(s[(len(s) - 1) // 2])
    summary = None
    if real_vals:
        real_vals.sort()
        n = len(real_vals)
        pos = -((-percentile * n) // 100)  # ceil
        pos = max(1, min(n, pos))
        summary = real_vals[pos - 1]

    return {"intervals": out_intervals, "summary": summary}
