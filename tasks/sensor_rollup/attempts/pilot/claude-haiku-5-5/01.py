def solve(data):
    readings = data["readings"]
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]

    # Resolve resent readings: highest 'received' per 'time', first in list on ties.
    best = {}
    for r in readings:
        t = r["time"]
        if t not in best or r["received"] > best[t]["received"]:
            best[t] = r

    # Remove suspect readings and assign the rest to intervals.
    buckets = [[] for _ in range(count)]
    end_limit = start + count * width
    for t, r in best.items():
        if r["suspect"]:
            continue
        if start < t <= end_limit:
            i = (t - start - 1) // width
            buckets[i].append(r["value"])

    # Compute interval values with filling.
    intervals = []
    last = None      # most recent median from a non-empty interval
    run = 0          # consecutive empty intervals so far
    for i in range(count):
        label = start + (i + 1) * width
        vals = buckets[i]
        if vals:
            vals.sort()
            n = len(vals)
            value = vals[(n - 1) // 2]
            last = value
            run = 0
            intervals.append({"label": label, "readings": n, "value": value, "alarm": False})
        else:
            run += 1
            if last is not None and run <= max_fill:
                value = last
            else:
                value = None
            intervals.append({"label": label, "readings": 0, "value": value, "alarm": False})

    # Alarm state machine.
    state = False
    for iv in intervals:
        v = iv["value"]
        if v is not None:
            if not state and v >= alarm_on:
                state = True
            elif state and v < alarm_off:
                state = False
        iv["alarm"] = state

    # Summary over intervals that have real readings.
    real_vals = sorted(
        iv["value"] for iv in intervals if iv["readings"] > 0
    )
    n = len(real_vals)
    if n == 0:
        summary = None
    else:
        p = (percentile * n + 99) // 100
        summary = real_vals[p - 1]

    return {"intervals": intervals, "summary": summary}
