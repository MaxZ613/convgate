def solve(data):
    readings = data.get("readings", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]

    # Resent readings: keep, per time, the one with highest received;
    # ties on received resolved by first occurrence in readings.
    best = {}
    for idx, r in enumerate(readings):
        t = r["time"]
        key = (r["received"], -idx)
        if t not in best or key > best[t][0]:
            best[t] = (key, r)

    # Remove suspect readings after selection.
    kept = [entry[1] for entry in best.values() if not entry[1]["suspect"]]

    # Assign readings to intervals.
    # Interval i covers (start + i*width, start + (i+1)*width]; label = start + (i+1)*width.
    buckets = [[] for _ in range(count)]
    for r in kept:
        t = r["time"]
        offset = t - start
        if offset <= 0:
            continue
        # smallest i with t <= start + (i+1)*width  => i = ceil(offset/width) - 1
        i = (offset + width - 1) // width - 1
        if 0 <= i < count:
            buckets[i].append(r["value"])

    # Median (lower of two middle values for even counts).
    def median(vals):
        s = sorted(vals)
        return s[(len(s) - 1) // 2]

    values = [None] * count
    nread = [0] * count
    for i in range(count):
        nread[i] = len(buckets[i])
        if nread[i] > 0:
            values[i] = median(buckets[i])

    # Fill empty intervals.
    filled = [False] * count
    run = 0
    last_val = None
    for i in range(count):
        if nread[i] > 0:
            last_val = values[i]
            run = 0
        else:
            if last_val is not None and run < max_fill:
                values[i] = last_val
                filled[i] = True
                run += 1
            else:
                values[i] = None
                run += 1  # further intervals beyond limit stay empty
                # ensure a run continues to be counted; no value assigned
            # if last_val is None, remains None

    # Alarm state machine.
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

    # Summary: percentile over intervals with values that are not filled.
    real = sorted(
        values[i] for i in range(count)
        if values[i] is not None and not filled[i] and nread[i] > 0
    )
    n = len(real)
    if n == 0:
        summary = None
    else:
        pos = -((-percentile * n) // 100)  # ceil
        pos = max(1, min(n, pos))
        summary = real[pos - 1]

    intervals = []
    for i in range(count):
        intervals.append({
            "label": start + (i + 1) * width,
            "readings": nread[i],
            "value": values[i],
            "alarm": alarms[i],
        })

    return {"intervals": intervals, "summary": summary}
