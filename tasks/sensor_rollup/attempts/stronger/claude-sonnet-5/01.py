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
        rec = r["received"]
        if t not in best:
            best[t] = (rec, idx, r)
        else:
            cur_rec, cur_idx, cur_r = best[t]
            if rec > cur_rec:
                best[t] = (rec, idx, r)
            elif rec == cur_rec and idx < cur_idx:
                best[t] = (rec, idx, r)

    # Step 2: remove suspect
    selected = []
    for rec, idx, r in best.values():
        if not r["suspect"]:
            selected.append(r)

    # Step 3: assign to intervals
    interval_readings = [[] for _ in range(count)]
    for r in selected:
        t = r["time"]
        if t < start:
            continue
        offset = t - start
        if offset < 0:
            continue
        idx = offset // width
        if idx < 0 or idx >= count:
            continue
        interval_readings[idx].append(r["value"])

    # Step 4: compute median per interval
    raw_values = [None] * count
    for i in range(count):
        vals = interval_readings[i]
        if vals:
            vals_sorted = sorted(vals)
            n = len(vals_sorted)
            if n % 2 == 1:
                median = vals_sorted[n // 2]
            else:
                median = vals_sorted[n // 2 - 1]
            raw_values[i] = median
        else:
            raw_values[i] = None

    # Step 5: fill
    final_values = [None] * count
    is_filled = [False] * count
    i = 0
    last_value = None
    fill_count = 0
    for i in range(count):
        if raw_values[i] is not None:
            final_values[i] = raw_values[i]
            is_filled[i] = False
            last_value = raw_values[i]
            fill_count = 0
        else:
            if last_value is not None and fill_count < max_fill:
                final_values[i] = last_value
                is_filled[i] = True
                fill_count += 1
            else:
                final_values[i] = None
                is_filled[i] = False
                # once we exceed max_fill, last_value should still be remembered
                # but no more filling until next real reading
                # Let's track separately

    # Need better fill logic: after max_fill exceeded, subsequent intervals have no value
    # until next real reading, at which point fill count resets.
    final_values = [None] * count
    is_filled = [False] * count
    last_value = None
    fill_count = 0
    have_last = False
    for i in range(count):
        if raw_values[i] is not None:
            final_values[i] = raw_values[i]
            is_filled[i] = False
            last_value = raw_values[i]
            have_last = True
            fill_count = 0
        else:
            if have_last and fill_count < max_fill:
                final_values[i] = last_value
                is_filled[i] = True
                fill_count += 1
            else:
                final_values[i] = None
                is_filled[i] = False
                # keep have_last as is, but further fills blocked since fill_count stays >= max_fill
                # actually fill_count stays same, doesn't increment, so it stays blocked forever
                # which is correct until next real reading resets it

    # Step 6: alarm
    alarms = [False] * count
    alarm_state = False
    for i in range(count):
        if final_values[i] is not None:
            v = final_values[i]
            if not alarm_state:
                if v >= alarm_on:
                    alarm_state = True
            else:
                if v < alarm_off:
                    alarm_state = False
        alarms[i] = alarm_state

    # Step 7: summary
    summary_values = []
    for i in range(count):
        if final_values[i] is not None and not is_filled[i]:
            summary_values.append(final_values[i])

    summary = None
    if summary_values:
        summary_values_sorted = sorted(summary_values)
        n = len(summary_values_sorted)
        pos = math.ceil(percentile * n / 100)
        if pos < 1:
            pos = 1
        if pos > n:
            pos = n
        summary = summary_values_sorted[pos - 1]

    # Build output
    intervals_out = []
    for i in range(count):
        label = start + (i + 1) * width
        num_readings = len(interval_readings[i])
        value = final_values[i]
        intervals_out.append({
            "label": label,
            "readings": num_readings,
            "value": value,
            "alarm": alarms[i]
        })

    return {
        "intervals": intervals_out,
        "summary": summary
    }
