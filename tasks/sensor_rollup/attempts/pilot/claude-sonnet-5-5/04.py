def solve(data):
    readings = data.get("readings", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    pct = data["percentile"]
    a_on = data["alarm_on"]
    a_off = data["alarm_off"]

    # Keep one reading per time: highest received, first in the list on ties.
    best = {}
    for r in readings:
        t = r["time"]
        if t not in best or r["received"] > best[t]["received"]:
            best[t] = r

    buckets = [[] for _ in range(count)]
    for t, r in best.items():
        if r["suspect"]:
            continue
        if t <= start:
            continue
        i = (t - start + width - 1) // width - 1
        if 0 <= i < count:
            buckets[i].append(r["value"])

    intervals = []
    real_values = []
    last_val = None
    fill_run = 0
    alarm = False
    for i in range(count):
        vals = buckets[i]
        n = len(vals)
        if n > 0:
            vals.sort()
            v = vals[(n - 1) // 2]
            real_values.append(v)
            last_val = v
            fill_run = 0
        else:
            if last_val is not None and fill_run < max_fill:
                v = last_val
                fill_run += 1
            else:
                v = None
                last_val = None
        if v is not None:
            if v >= a_on:
                alarm = True
            elif v < a_off:
                alarm = False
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
        pos = (pct * n + 99) // 100
        pos = max(1, min(n, pos))
        summary = real_values[pos - 1]

    return {"intervals": intervals, "summary": summary}
