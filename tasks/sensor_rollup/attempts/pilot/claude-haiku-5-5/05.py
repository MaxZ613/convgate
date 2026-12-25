def solve(data):
    readings = data.get("readings", []) or []
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]

    # Step 1: select latest-received reading per time (ties -> first in list)
    chosen = {}
    for r in readings:
        t = r["time"]
        rec = r["received"]
        if t not in chosen or rec > chosen[t]["received"]:
            chosen[t] = r

    # Step 2: remove suspect readings after selection
    # Step 3: bucket into intervals
    buckets = [[] for _ in range(count)]
    for r in chosen.values():
        if r["suspect"]:
            continue
        idx = (r["time"] - start - 1) // width
        if 0 <= idx < count:
            buckets[idx].append(r["value"])

    # Step 4: interval values
    values = [None] * count
    nread = [0] * count
    real_values = []
    prev_value = None
    fill_run = 0
    for i in range(count):
        b = buckets[i]
        if b:
            b.sort()
            med = b[(len(b) - 1) // 2]
            values[i] = med
            nread[i] = len(b)
            real_values.append(med)
            prev_value = med
            fill_run = 0
        else:
            if prev_value is not None and fill_run < max_fill:
                values[i] = prev_value
                fill_run += 1
            else:
                values[i] = None
                prev_value = None
                fill_run = 0

    # Step 5: alarm
    alarm_states = [False] * count
    state = False
    for i in range(count):
        v = values[i]
        if v is not None:
            if not state and v >= alarm_on:
                state = True
            elif state and v < alarm_off:
                state = False
        alarm_states[i] = state

    # Step 6: summary
    summary = None
    if real_values:
        vals = sorted(real_values)
        n = len(vals)
        pos = (percentile * n + 99) // 100
        summary = vals[pos - 1]

    intervals = []
    for i in range(count):
        intervals.append({
            "label": start + (i + 1) * width,
            "readings": nread[i],
            "value": values[i],
            "alarm": alarm_states[i],
        })

    return {"intervals": intervals, "summary": summary}
