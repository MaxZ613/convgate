def solve(data):
    readings = data["readings"]
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    p = data["percentile"]
    on = data["alarm_on"]
    off = data["alarm_off"]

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

    vals = [None] * count
    counts = [0] * count
    real = []
    run = 0
    have_prev = False
    for i in range(count):
        b = buckets[i]
        counts[i] = len(b)
        if b:
            b.sort()
            v = b[(len(b) - 1) // 2]
            vals[i] = v
            real.append(v)
            have_prev = True
            run = 0
        else:
            if have_prev:
                run += 1
                if run <= max_fill and vals[i - 1] is not None:
                    vals[i] = vals[i - 1]

    out = []
    alarm = False
    for i in range(count):
        v = vals[i]
        if v is not None:
            if alarm:
                if v < off:
                    alarm = False
            else:
                if v >= on:
                    alarm = True
        out.append({"label": start + (i + 1) * width,
                    "readings": counts[i],
                    "value": v,
                    "alarm": alarm})

    summary = None
    if real:
        real.sort()
        n = len(real)
        pos = (p * n + 99) // 100
        pos = max(1, min(n, pos))
        summary = real[pos - 1]

    return {"intervals": out, "summary": summary}
