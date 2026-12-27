def solve(data):
    readings = data.get("readings", []) or []
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]

    # Resent readings: for each time, keep the one with highest received;
    # ties on received go to the one appearing first in readings.
    best = {}
    for idx, r in enumerate(readings):
        t = r["time"]
        key = (r["received"], -idx)
        if t not in best or key > best[t][0]:
            best[t] = (key, r)

    # Remove suspect readings after selection.
    selected = [entry[1] for entry in best.values() if not entry[1]["suspect"]]

    # Bucket into intervals: interval i covers (start + i*width, start + (i+1)*width]
    buckets = [[] for _ in range(count)]
    for r in selected:
        t = r["time"]
        diff = t - start
        if diff <= 0:
            continue
        # t in (start + i*w, start + (i+1)*w]  ->  i = ceil(diff / w) - 1
        i = -(-diff // width) - 1
        if 0 <= i < count:
            buckets[i].append(r["value"])

    def median(vals):
        s = sorted(vals)
        n = len(s)
        return s[(n - 1) // 2]

    values = [None] * count
    counts = [0] * count
    for i in range(count):
        counts[i] = len(buckets[i])
        if buckets[i]:
            values[i] = median(buckets[i])

    # Filling: intervals without readings take the previous interval's value,
    # for at most max_fill consecutive intervals.
    filled_values = [None] * count
    run = 0  # number of consecutive filled intervals so far
    last = None  # value of the last interval with readings (or filled)
    have_source = False
    for i in range(count):
        if counts[i] > 0:
            filled_values[i] = values[i]
            last = values[i]
            have_source = True
            run = 0
        else:
            if have_source and run < max_fill:
                run += 1
                filled_values[i] = last
                # the filled value propagates as the "previous interval's value"
                # and the run counter tracks consecutive filled intervals
            else:
                filled_values[i] = None
                # once the fill limit is exceeded, no further fills until a
                # real interval appears; keep have_source semantics
                last = None
                have_source = False
                run = 0

    # Alarm
    alarm = False
    alarms = [False] * count
    for i in range(count):
        v = filled_values[i]
        if v is not None:
            if not alarm and v >= alarm_on:
                alarm = True
            elif alarm and v < alarm_off:
                alarm = False
        alarms[i] = alarm

    # Summary over intervals with a real computed value (non-filled, with readings)
    real = [values[i] for i in range(count) if counts[i] > 0]
    if real:
        real_sorted = sorted(real)
        n = len(real_sorted)
        # position = ceil(percentile * n / 100), 1-based
        pos = -(-percentile * n // 100)
        summary = real_sorted[pos - 1]
    else:
        summary = None

    intervals = []
    for i in range(count):
        intervals.append({
            "label": start + (i + 1) * width,
            "readings": counts[i],
            "value": filled_values[i],
            "alarm": alarms[i],
        })

    return {"intervals": intervals, "summary": summary}
