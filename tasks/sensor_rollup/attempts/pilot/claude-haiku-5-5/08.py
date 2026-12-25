def solve(data):
    readings = data.get("readings", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]

    # 1. Resent readings: keep highest 'received' per 'time'; ties -> first in list.
    best = {}
    for r in readings:
        t = r["time"]
        cur = best.get(t)
        if cur is None or r["received"] > cur["received"]:
            best[t] = r

    # 2. Remove suspect readings and bucket the rest into intervals.
    buckets = [[] for _ in range(count)]
    for t, r in best.items():
        if r["suspect"]:
            continue
        d = t - start
        if d <= 0:
            continue
        i = (d - 1) // width
        if 0 <= i < count:
            buckets[i].append(r["value"])

    # 3. Interval values with filling.
    values = [None] * count
    counts = [0] * count
    run = 0  # consecutive filled intervals ending at previous index
    for i in range(count):
        b = buckets[i]
        if b:
            b.sort()
            values[i] = b[(len(b) - 1) // 2]
            counts[i] = len(b)
            run = 0
        else:
            if i > 0 and values[i - 1] is not None and run < max_fill:
                values[i] = values[i - 1]
                run += 1
            else:
                values[i] = None
                run = 0

    # 4. Alarm states.
    intervals = []
    alarm = False
    for i in range(count):
        v = values[i]
        if v is not None:
            if v >= alarm_on:
                alarm = True
            elif v < alarm_off:
                alarm = False
        intervals.append({
            "label": start + (i + 1) * width,
            "readings": counts[i],
            "value": v,
            "alarm": alarm,
        })

    # Summary: only intervals with real readings.
    real = sorted(buckets_val for i, buckets_val in enumerate(values) if counts[i] > 0)
    n = len(real)
    if n == 0:
        summary = None
    else:
        p = (percentile * n + 99) // 100
        summary = real[p - 1]

    return {"intervals": intervals, "summary": summary}
