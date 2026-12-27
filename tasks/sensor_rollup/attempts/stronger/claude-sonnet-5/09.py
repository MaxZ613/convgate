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

    # Select best reading per time: highest received, then first in list
    best = {}  # time -> (received, index, value, suspect)
    for idx, r in enumerate(readings):
        t = r["time"]
        rec = r["received"]
        if t not in best:
            best[t] = (rec, idx, r["value"], r["suspect"])
        else:
            cur_rec, cur_idx, _, _ = best[t]
            if rec > cur_rec:
                best[t] = (rec, idx, r["value"], r["suspect"])
            elif rec == cur_rec and idx < cur_idx:
                best[t] = (rec, idx, r["value"], r["suspect"])

    # Remove suspect
    final_readings = []
    for t, (rec, idx, value, suspect) in best.items():
        if not suspect:
            final_readings.append((t, value))

    # Assign readings to intervals
    interval_values = [[] for _ in range(count)]
    for t, value in final_readings:
        if t < start:
            continue
        offset = t - start
        if offset < 0:
            continue
        idx = offset // width
        if idx < 0 or idx >= count:
            continue
        # check interval boundaries: includes end second, excludes begin
        # interval i covers (start + i*width, start + (i+1)*width]
        interval_start = start + idx * width
        interval_end = start + (idx + 1) * width
        if t > interval_start and t <= interval_end:
            interval_values[idx].append(value)
        else:
            # shouldn't happen given calc, but double check adjacent
            continue

    # Compute median value per interval (lower of two middles if even)
    raw_values = [None] * count
    readings_count = [0] * count
    for i in range(count):
        vals = interval_values[i]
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
    is_filled = [False] * count
    last_value = None
    fill_count = 0
    for i in range(count):
        if raw_values[i] is not None:
            final_values[i] = raw_values[i]
            last_value = raw_values[i]
            fill_count = 0
        else:
            if last_value is not None and fill_count < max_fill:
                final_values[i] = last_value
                is_filled[i] = True
                fill_count += 1
            else:
                final_values[i] = None
                # don't reset last_value, but once we exceed max_fill, further intervals stay None
                # but fill_count should keep increasing? Let's think carefully.

    # Need to reconsider fill logic: "At most max_fill intervals in a row are filled."
    # So after max_fill filled intervals in a row, further intervals until next reading have no value.
    # Let's redo this properly.
    final_values = [None] * count
    is_filled = [False] * count
    last_value = None
    fill_count = 0
    for i in range(count):
        if raw_values[i] is not None:
            final_values[i] = raw_values[i]
            last_value = raw_values[i]
            fill_count = 0
        else:
            if last_value is not None and fill_count < max_fill:
                final_values[i] = last_value
                is_filled[i] = True
                fill_count += 1
            else:
                final_values[i] = None
                # last_value stays same, but we've exhausted fill budget until next real reading
                # we need to prevent further filling until a new raw value appears
                # increment fill_count anyway so it stays >= max_fill till reset
                fill_count += 1

    # Alarm computation
    alarm_states = [False] * count
    alarm = False
    for i in range(count):
        v = final_values[i]
        if v is not None:
            if not alarm and v >= alarm_on:
                alarm = True
            elif alarm and v < alarm_off:
                alarm = False
        alarm_states[i] = alarm

    # Summary: percentile of values that are not filled and not None
    summary_values = []
    for i in range(count):
        if final_values[i] is not None and not is_filled[i]:
            summary_values.append(final_values[i])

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
            "alarm": alarm_states[i]
        })

    return {
        "intervals": intervals_out,
        "summary": summary
    }
