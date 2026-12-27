import math

def solve(data):
    readings = data["readings"]
    start = data["start"]
    width = data["width"]
    count = data["count"]
    max_fill = data["max_fill"]
    percentile = data["percentile"]
    alarm_on = data["alarm_on"]
    alarm_off = data["alarm_off"]

    # Step 1: dedupe by time - keep highest received, tie-break first in list
    best = {}  # time -> (received, index, reading)
    for idx, r in enumerate(readings):
        t = r["time"]
        rec = r["received"]
        if t not in best:
            best[t] = (rec, idx, r)
        else:
            cur_rec, cur_idx, cur_r = best[t]
            if rec > cur_rec:
                best[t] = (rec, idx, r)
            elif rec == cur_rec and idx < cur_idx:
                best[t] = (rec, idx, r)

    selected = [v[2] for v in best.values()]

    # Remove suspect
    selected = [r for r in selected if not r["suspect"]]

    # Assign to intervals
    # interval i covers (start + i*width, start + (i+1)*width]
    interval_readings = [[] for _ in range(count)]

    for r in selected:
        t = r["time"]
        if t <= start:
            continue
        offset = t - start
        if offset <= 0:
            continue
        idx = (offset - 1) // width
        if 0 <= idx < count:
            interval_readings[idx].append(r["value"])

    # Compute median value per interval (raw, before filling)
    raw_values = [None] * count
    readings_count = [0] * count

    for i in range(count):
        vals = interval_readings[i]
        readings_count[i] = len(vals)
        if vals:
            svals = sorted(vals)
            n = len(svals)
            if n % 2 == 1:
                median = svals[n // 2]
            else:
                median = svals[n // 2 - 1]
            raw_values[i] = median

    # Fill intervals
    final_values = [None] * count
    fill_count_consec = 0  # how many consecutive fills so far
    last_value = None
    started = False

    for i in range(count):
        if raw_values[i] is not None:
            final_values[i] = raw_values[i]
            last_value = raw_values[i]
            fill_count_consec = 0
            started = True
        else:
            if started and fill_count_consec < max_fill:
                final_values[i] = last_value
                fill_count_consec += 1
            else:
                final_values[i] = None
                # once we exceed max_fill, further intervals also None until next real reading
                # but we need to reset "started" tracking - the fill should stop until next reading
                # once fill limit hit, subsequent fills should not happen until a new raw value appears
                # set started = False effectively? No - we just need fill_count_consec to stay >= max_fill forever until a real value resets it
                # Since fill_count_consec only resets on a raw value, this is already handled

    # Alarm computation
    alarms = [False] * count
    alarm_state = False  # off before first interval
    for i in range(count):
        v = final_values[i]
        if v is not None:
            if not alarm_state:
                if v >= alarm_on:
                    alarm_state = True
            else:
                if v < alarm_off:
                    alarm_state = False
        alarms[i] = alarm_state

    # Summary: percentile of interval values that have readings (not filled, not null)
    summary_values = []
    for i in range(count):
        if readings_count[i] > 0 and raw_values[i] is not None:
            summary_values.append(raw_values[i])

    summary = None
    if summary_values:
        svals = sorted(summary_values)
        n = len(svals)
        pos = math.ceil(percentile * n / 100)
        if pos < 1:
            pos = 1
        if pos > n:
            pos = n
        summary = svals[pos - 1]

    intervals_out = []
    for i in range(count):
        label = start + (i + 1) * width
        intervals_out.append({
            "label": label,
            "readings": readings_count[i],
            "value": final_values[i] if final_values[i] is not None else None,
            "alarm": alarms[i]
        })

    return {"intervals": intervals_out, "summary": summary}
