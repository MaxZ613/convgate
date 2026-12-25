def solve(data):
    readings = data["readings"]
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]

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
    values = []
    real_values = []
    prev = None
    run = 0
    for i in range(count):
        b = buckets[i]
        if b:
            b.sort()
            v = b[(len(b) - 1) // 2]
            run = 0
            real_values.append(v)
        else:
            if prev is not None and run < max_fill:
                v = prev
                run += 1
            else:
                v = None
        values.append(v)
        prev = v

    on = False
    for i in range(count):
        v = values[i]
        if v is not None:
            if not on:
                if v >= alarm_on:
                    on = True
            else:
                if v < alarm_off:
                    on = False
        intervals.append({
            "label": start + (i + 1) * width,
            "readings": len(buckets[i]),
            "value": v,
            "alarm": on,
        })

    summary = None
    n = len(real_values)
    if n:
        real_values.sort()
        pos = (percentile * n + 99) // 100
        pos = max(1, min(n, pos))
        summary = real_values[pos - 1]

    return {"intervals": intervals, "summary": summary}
