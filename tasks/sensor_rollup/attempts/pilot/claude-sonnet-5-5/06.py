def solve(data):
    readings = data.get("readings", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    p = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]

    # Pick one reading per time: highest received, first in the list on ties.
    best = {}
    for r in readings:
        t = r["time"]
        if t not in best or r["received"] > best[t]["received"]:
            best[t] = r

    # Suspect readings are removed only after the selection.
    buckets = [[] for _ in range(count)]
    for t, r in best.items():
        if r["suspect"]:
            continue
        if t <= start:
            continue
        idx = (t - start - 1) // width
        if 0 <= idx < count:
            buckets[idx].append(r["value"])

    intervals = []
    real_values = []
    prev_val = None
    fill_run = 0
    alarm = False
    for i in range(count):
        vals = sorted(buckets[i])
        n = len(vals)
        if n > 0:
            v = vals[(n - 1) // 2]
            real_values.append(v)
            fill_run = 0
        else:
            if prev_val is not None and fill_run < max_fill:
                v = prev_val
                fill_run += 1
            else:
                v = None
        if v is not None:
            if not alarm:
                if v >= alarm_on:
                    alarm = True
            else:
                if v < alarm_off:
                    alarm = False
        prev_val = v
        intervals.append({
            "label": start + (i + 1) * width,
            "readings": n,
            "value": v,
            "alarm": alarm,
        })

    summary = None
    if real_values:
        real_values.sort()
        n = len(real_values)
        pos = (p * n + 99) // 100
        pos = max(1, min(n, pos))
        summary = real_values[pos - 1]

    return {"intervals": intervals, "summary": summary}
