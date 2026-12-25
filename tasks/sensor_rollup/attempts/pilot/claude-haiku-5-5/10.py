def solve(data):
    readings = data.get("readings", []) or []
    start = int(data["start"])
    width = int(data["width"])
    count = int(data["count"])
    max_fill = int(data["max_fill"])
    percentile = int(data["percentile"])
    alarm_on = int(data["alarm_on"])
    alarm_off = int(data["alarm_off"])

    # Step 1: resent readings — highest received per time, ties -> first in list
    best = {}  # time -> (received, reading)
    for r in readings:
        t = int(r["time"])
        rec = int(r["received"])
        if t not in best or rec > best[t][0]:
            best[t] = (rec, r)

    # Step 2: remove suspect readings after selection
    kept = [(t, rv[1]) for t, rv in best.items() if not rv[1]["suspect"]]

    # Step 3: bin into intervals
    bins = [[] for _ in range(count)]
    for t, r in kept:
        i = (t - start - 1) // width
        if 0 <= i < count:
            bins[i].append(int(r["value"]))

    # Step 4: interval values with filling
    intervals_info = []  # (label, nreadings, value)
    prev_value = None
    run = 0
    for i in range(count):
        label = start + (i + 1) * width
        vals = bins[i]
        if vals:
            vals.sort()
            med = vals[(len(vals) - 1) // 2]
            prev_value = med
            run = 0
            intervals_info.append((label, len(vals), med))
        else:
            if prev_value is not None and run + 1 <= max_fill:
                run += 1
                intervals_info.append((label, 0, prev_value))
            else:
                run = run + 1 if prev_value is not None else 0
                prev_value = None
                intervals_info.append((label, 0, None))

    # Step 5: alarm
    alarm = False
    out_intervals = []
    for label, nr, val in intervals_info:
        if val is not None:
            if not alarm:
                if val >= alarm_on:
                    alarm = True
            else:
                if val < alarm_off:
                    alarm = False
        out_intervals.append({
            "label": label,
            "readings": nr,
            "value": val,
            "alarm": alarm,
        })

    # Step 6: summary over intervals with real readings
    real_vals = sorted(v for _, nr, v in intervals_info if nr > 0 and v is not None)
    n = len(real_vals)
    if n == 0:
        summary = None
    else:
        p = (percentile * n + 99) // 100
        summary = real_vals[p - 1]

    return {"intervals": out_intervals, "summary": summary}
