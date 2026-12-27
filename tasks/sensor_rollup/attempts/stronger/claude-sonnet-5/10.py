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

    # Step 1: select best reading per time
    best = {}  # time -> (received, index, value, suspect)
    for idx, r in enumerate(readings):
        t = r["time"]
        received = r["received"]
        value = r["value"]
        suspect = r["suspect"]
        if t not in best:
            best[t] = (received, idx, value, suspect)
        else:
            cur_received, cur_idx, _, _ = best[t]
            if received > cur_received:
                best[t] = (received, idx, value, suspect)
            elif received == cur_received and idx < cur_idx:
                best[t] = (received, idx, value, suspect)

    # Step 2: remove suspect
    final_readings = []
    for t, (received, idx, value, suspect) in best.items():
        if not suspect:
            final_readings.append((t, value))

    # Step 3: assign to intervals
    interval_values = [[] for _ in range(count)]
    for t, value in final_readings:
        if t < start:
            continue
        offset = t - start
        interval_idx = offset // width
        if interval_idx < 0 or interval_idx >= count:
            continue
        # check boundary: interval includes the second at which it ends, excludes at which it begins
        # interval i covers (start + i*width, start + (i+1)*width]
        # so t must satisfy start + i*width < t <= start + (i+1)*width
        lower = start + interval_idx * width
        upper = start + (interval_idx + 1) * width
        if lower < t <= upper:
            interval_values[interval_idx].append(value)
        else:
            # recompute properly using division
            # t - start should be in (i*width, (i+1)*width]
            # offset = t - start, we need offset in (i*width, (i+1)*width]
            # i = ceil(offset/width) - 1, let's redo this calculation entirely
            pass

    # Redo step 3 properly
    interval_values = [[] for _ in range(count)]
    for t, value in final_readings:
        offset = t - start
        if offset <= 0:
            continue
        # find i such that i*width < offset <= (i+1)*width
        # i = ceil(offset/width) - 1
        i = math.ceil(offset / width) - 1
        if 0 <= i < count:
            interval_values[i].append(value)

    # Step 4: compute median for each interval
    raw_values = [None] * count
    readings_count = [0] * count
    for i in range(count):
        vals = interval_values[i]
        readings_count[i] = len(vals)
        if vals:
            sorted_vals = sorted(vals)
            n = len(sorted_vals)
            if n % 2 == 1:
                median = sorted_vals[n // 2]
            else:
                median = sorted_vals[n // 2 - 1]
            raw_values[i] = median

    # Step 5: fill intervals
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
                # once we exceed max_fill, last_value should stop propagating until next real reading
                # but we still need to not reset last_value; just don't fill further
                # However once we've failed to fill, subsequent ones should also not fill until next real value
                if last_value is not None and fill_count >= max_fill:
                    # mark that we can't fill anymore until a new raw value appears
                    pass

    # Need to fix: after exceeding max_fill, last_value should effectively become unusable until next raw value
    final_values = [None] * count
    is_filled = [False] * count
    last_value = None
    fill_count = 0
    can_fill = False
    for i in range(count):
        if raw_values[i] is not None:
            final_values[i] = raw_values[i]
            last_value = raw_values[i]
            fill_count = 0
            can_fill = True
        else:
            if can_fill and fill_count < max_fill:
                final_values[i] = last_value
                is_filled[i] = True
                fill_count += 1
                if fill_count >= max_fill:
                    can_fill = False
            else:
                final_values[i] = None

    # Step 6: alarm computation
    alarms = [False] * count
    alarm_state = False
    for i in range(count):
        if final_values[i] is not None:
            v = final_values[i]
            if v >= alarm_on:
                alarm_state = True
            elif v < alarm_off:
                alarm_state = False
        alarms[i] = alarm_state

    # Step 7: summary - percentile of interval values, excluding filled and no-value
    summary_values = []
    for i in range(count):
        if final_values[i] is not None and not is_filled[i]:
            summary_values.append(final_values[i])

    summary = None
    if summary_values:
        sorted_summary = sorted(summary_values)
        n = len(sorted_summary)
        pos = math.ceil(percentile * n / 100)
        if pos < 1:
            pos = 1
        if pos > n:
            pos = n
        summary = sorted_summary[pos - 1]

    # Build output
    intervals = []
    for i in range(count):
        label = start + (i + 1) * width
        intervals.append({
            "label": label,
            "readings": readings_count[i],
            "value": final_values[i] if final_values[i] is not None else None,
            "alarm": alarms[i]
        })

    return {
        "intervals": intervals,
        "summary": summary
    }
