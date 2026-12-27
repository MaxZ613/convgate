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
    best = {}  # time -> (received, index, reading)
    for idx, r in enumerate(readings):
        t = r["time"]
        if t not in best:
            best[t] = (r["received"], idx, r)
        else:
            rec, i, _ = best[t]
            if r["received"] > rec:
                best[t] = (r["received"], idx, r)
            # if equal received, keep the one with smaller idx (first in list)
            # since we only update on strictly greater, first stays if equal

    # Remove suspect readings
    selected = [v[2] for v in best.values() if not v[2]["suspect"]]

    # Assign to intervals
    interval_readings = [[] for _ in range(count)]
    for r in selected:
        t = r["time"]
        if t <= start:
            continue
        offset = t - start
        idx = (offset - 1) // width
        if 0 <= idx < count:
            interval_readings[idx].append(r["value"])

    # Compute median value per interval (raw, before fill)
    raw_values = [None] * count
    for i in range(count):
        vals = interval_readings[i]
        if vals:
            svals = sorted(vals)
            n = len(svals)
            if n % 2 == 1:
                raw_values[i] = svals[n // 2]
            else:
                raw_values[i] = svals[n // 2 - 1]

    # Fill intervals
    final_values = [None] * count
    fill_count_in_row = 0
    last_value = None
    have_seen_first = False

    for i in range(count):
        if raw_values[i] is not None:
            final_values[i] = raw_values[i]
            last_value = raw_values[i]
            fill_count_in_row = 0
            have_seen_first = True
        else:
            if not have_seen_first:
                final_values[i] = None
            else:
                if fill_count_in_row < max_fill:
                    final_values[i] = last_value
                    fill_count_in_row += 1
                else:
                    final_values[i] = None
                    # keep counting? Once exceeded, further are also None until next reading
                    # but we need to still not fill even if fill_count_in_row would stay same
                    # Let's just mark as permanently blocked until next real reading
                    fill_count_in_row += 1  # keep incrementing, doesn't matter since > max_fill always

    # Alarm computation
    alarms = [False] * count
    current_alarm = False
    for i in range(count):
        v = final_values[i]
        if v is not None:
            if current_alarm:
                if v < alarm_off:
                    current_alarm = False
            else:
                if v >= alarm_on:
                    current_alarm = True
        alarms[i] = current_alarm

    # Build intervals output
    intervals_out = []
    summary_values = []
    for i in range(count):
        label = start + (i + 1) * width
        num_readings = len(interval_readings[i])
        value = final_values[i]
        is_filled = (raw_values[i] is None) and (value is not None)
        if not is_filled and value is not None:
            summary_values.append(value)
        intervals_out.append({
            "label": label,
            "readings": num_readings,
            "value": value,
            "alarm": alarms[i]
        })

    # Summary
    if summary_values:
        svals = sorted(summary_values)
        n = len(svals)
        pos = math.ceil(percentile * n / 100)
        if pos < 1:
            pos = 1
        if pos > n:
            pos = n
        summary = svals[pos - 1]
    else:
        summary = None

    return {"intervals": intervals_out, "summary": summary}
