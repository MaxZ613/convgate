def solve(data):
    readings = data.get("readings", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]

    # Resend handling: per time, keep the reading with highest `received`;
    # ties on `received` go to the one appearing first in `readings`.
    best = {}
    for idx, r in enumerate(readings):
        t = r["time"]
        key = (r["received"], -idx)
        if t not in best or key > best[t][0]:
            best[t] = (key, r)

    # Remove suspect readings after selection.
    kept = [entry[1] for entry in best.values() if not entry[1]["suspect"]]

    # Assign readings to intervals. Interval i covers (start + i*width, start + (i+1)*width].
    buckets = [[] for _ in range(count)]
    for r in kept:
        t = r["time"]
        offset = t - start
        if offset <= 0:
            continue
        # smallest i with start + (i+1)*width >= t  => i = ceil(offset/width) - 1
        i = (offset + width - 1) // width - 1
        if 0 <= i < count:
            buckets[i].append(r["value"])

    # Median (lower middle for even counts).
    values = [None] * count
    nreads = [0] * count
    for i in range(count):
        vals = buckets[i]
        nreads[i] = len(vals)
        if vals:
            s = sorted(vals)
            values[i] = s[(len(s) - 1) // 2]

    # Fill empty intervals from the previous interval, at most max_fill in a row.
    filled = [False] * count
    last_value = None
    run = 0
    for i in range(count):
        if nreads[i] > 0:
            last_value = values[i]
            run = 0
        else:
            if last_value is not None and run < max_fill:
                values[i] = last_value
                filled[i] = True
                run += 1
            else:
                values[i] = None
                # run stays; once a gap exceeds max_fill, nothing further fills
                # until a real reading is seen
                run += 1 if last_value is not None else 0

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

    # Summary over intervals with a value that are not filled.
    summ_vals = sorted(
        values[i] for i in range(count)
        if values[i] is not None and nreads[i] > 0
    )
    summary = None
    n = len(summ_vals)
    if n > 0:
        pos = -(-percentile * n // 100)  # ceil
        if pos < 1:
            pos = 1
        if pos > n:
            pos = n
        summary = summ_vals[pos - 1]

    intervals = []
    for i in range(count):
        intervals.append({
            "label": start + (i + 1) * width,
            "readings": nreads[i],
            "value": values[i],
            "alarm": alarms[i],
        })

    return {"intervals": intervals, "summary": summary}
