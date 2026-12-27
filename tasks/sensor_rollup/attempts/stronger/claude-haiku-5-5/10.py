def solve(data):
    readings = data.get("readings", [])
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]

    # Resent readings: for each time, keep the one with highest received;
    # ties on received go to the one appearing first in the list.
    best = {}
    for idx, r in enumerate(readings):
        t = r["time"]
        key = (r["received"], -idx)
        if t not in best or key > best[t][0]:
            best[t] = (key, r)

    # Remove suspect readings after selection.
    selected = [entry[1] for entry in best.values() if not entry[1]["suspect"]]

    # Bucket readings into intervals. Interval i covers (start+i*w, start+(i+1)*w].
    buckets = [[] for _ in range(count)]
    for r in selected:
        t = r["time"]
        diff = t - start
        if diff <= 0:
            continue
        # index i such that start + i*w < t <= start + (i+1)*w
        i = (diff - 1) // width
        if 0 <= i < count:
            buckets[i].append(r["value"])

    # Median (lower of the two middle values for even counts).
    def median(vals):
        s = sorted(vals)
        return s[(len(s) - 1) // 2]

    raw_values = [None] * count
    readings_count = [0] * count
    for i in range(count):
        readings_count[i] = len(buckets[i])
        if buckets[i]:
            raw_values[i] = median(buckets[i])

    # Fill and assign values.
    values = [None] * count
    filled_run = 0
    last_value = None
    for i in range(count):
        if buckets[i]:
            values[i] = raw_values[i]
            last_value = raw_values[i]
            filled_run = 0
        else:
            if last_value is not None and filled_run < max_fill:
                values[i] = last_value
                filled_run += 1
            else:
                values[i] = None
                # Once the run limit is exceeded (or no prior value), the
                # gap continues until the next interval with readings.
                filled_run = max_fill + 1 if last_value is not None else 0
                last_value = last_value if last_value is None else last_value
                # Mark that further empty intervals stay empty.
                if last_value is not None:
                    last_value = None

    # Alarm state machine.
    intervals = []
    alarm = False
    for i in range(count):
        v = values[i]
        if v is not None:
            if not alarm and v >= alarm_on:
                alarm = True
            elif alarm and v < alarm_off:
                alarm = False
        intervals.append({
            "label": start + (i + 1) * width,
            "readings": readings_count[i],
            "value": v,
            "alarm": alarm,
        })

    # Summary percentile over intervals that have a real (non-filled) value.
    present = sorted(
        intervals[i]["value"] for i in range(count)
        if buckets[i] and intervals[i]["value"] is not None
    )
    n = len(present)
    if n == 0:
        summary = None
    else:
        pos = -(-percentile * n // 100)  # ceiling
        if pos < 1:
            pos = 1
        summary = present[pos - 1]

    return {"intervals": intervals, "summary": summary}
