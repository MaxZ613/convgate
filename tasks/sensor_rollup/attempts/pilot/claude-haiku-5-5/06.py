def solve(data):
    readings = data.get("readings", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]

    # Step 1: select one reading per time (highest received, earliest on ties)
    best = {}
    for idx, r in enumerate(readings):
        t = r["time"]
        if t not in best or r["received"] > best[t][0]:
            best[t] = (r["received"], idx, r)

    # Step 2: remove suspect readings and bucket into intervals
    buckets = [[] for _ in range(count)]
    end_limit = start + count * width
    for t, (_, _, r) in best.items():
        if r["suspect"]:
            continue
        if start < t <= end_limit:
            i = (t - start - 1) // width
            buckets[i].append(r["value"])

    # Step 3: interval values with filling
    intervals_info = []
    last = None      # value of the previous interval, None if no value
    fill_run = 0
    for i in range(count):
        vals = buckets[i]
        label = start + (i + 1) * width
        if vals:
            vals.sort()
            value = vals[(len(vals) - 1) // 2]
            n_read = len(vals)
            fill_run = 0
            last = value
        else:
            n_read = 0
            if last is not None and fill_run < max_fill:
                value = last
                fill_run += 1
            else:
                value = None
                last = None
        intervals_info.append((label, n_read, value))

    # Step 4: alarm
    alarm = False
    out_intervals = []
    real_values = []
    for label, n_read, value in intervals_info:
        if value is not None:
            if not alarm:
                if value >= alarm_on:
                    alarm = True
            else:
                if value < alarm_off:
                    alarm = False
        out_intervals.append({
            "label": label,
            "readings": n_read,
            "value": value,
            "alarm": alarm,
        })
        if n_read > 0:
            real_values.append(value)

    # Step 5: summary
    summary = None
    n = len(real_values)
    if n > 0:
        real_values.sort()
        k = (percentile * n + 99) // 100
        summary = real_values[k - 1]

    return {"intervals": out_intervals, "summary": summary}
