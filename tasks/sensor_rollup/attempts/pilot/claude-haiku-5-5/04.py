def solve(data):
    readings = data.get("readings", []) or []
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]

    # Step 1: deduplicate by time, keeping highest received (first in order on ties).
    best = {}
    for r in readings:
        t = r["time"]
        if t not in best or r["received"] > best[t]["received"]:
            best[t] = r

    # Step 2: remove suspect readings after selection.
    selected = [r for r in best.values() if not r["suspect"]]

    # Step 3: assign to intervals.
    buckets = [[] for _ in range(count)]
    end_limit = start + count * width
    for r in selected:
        t = r["time"]
        if start < t <= end_limit:
            idx = (t - start - 1) // width
            buckets[idx].append(r["value"])

    intervals = []
    prev_value = None   # value of the previous interval (None if no value)
    run = 0             # length of current run of empty intervals
    values_for_summary = []

    alarm = False
    for i in range(count):
        label = start + (i + 1) * width
        vals = buckets[i]
        n_read = len(vals)
        if n_read > 0:
            vals.sort()
            value = vals[(n_read - 1) // 2]
            run = 0
            values_for_summary.append(value)
        else:
            run += 1
            if prev_value is not None and run <= max_fill:
                value = prev_value
            else:
                value = None

        # Alarm update
        if value is not None:
            if not alarm:
                if value >= alarm_on:
                    alarm = True
            else:
                if value < alarm_off:
                    alarm = False

        intervals.append({
            "label": label,
            "readings": n_read,
            "value": value,
            "alarm": alarm,
        })
        prev_value = value

    # Step 5: summary.
    summary = None
    n = len(values_for_summary)
    if n > 0:
        values_for_summary.sort()
        pos = (percentile * n + 99) // 100
        summary = values_for_summary[pos - 1]

    return {"intervals": intervals, "summary": summary}
