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

    # Select best reading per time: highest received, ties -> first in readings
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
            # tie: keep first in readings (lower idx), since we only replace on strictly greater rec
            # if rec == cur_rec, do nothing (keep first)

    selected = [v[2] for v in best.values() if not v[2]["suspect"]]

    # Assign to intervals
    interval_readings = [[] for _ in range(count)]
    for r in selected:
        t = r["time"]
        if t < start:
            continue
        offset = t - start
        idx = offset // width
        if idx < 0 or idx >= count:
            continue
        interval_readings[idx].append(r["value"])

    # Compute median per interval
    interval_values = [None] * count
    interval_counts = [0] * count
    for i in range(count):
        vals = interval_readings[i]
        interval_counts[i] = len(vals)
        if vals:
            vals_sorted = sorted(vals)
            n = len(vals_sorted)
            if n % 2 == 1:
                median = vals_sorted[n // 2]
            else:
                median = vals_sorted[n // 2 - 1]
            interval_values[i] = median

    # Fill intervals
    final_values = [None] * count
    is_filled = [False] * count
    has_value = [False] * count

    started = False
    fill_run = 0
    last_value = None

    for i in range(count):
        if interval_values[i] is not None:
            final_values[i] = interval_values[i]
            has_value[i] = True
            is_filled[i] = False
            started = True
            fill_run = 0
            last_value = interval_values[i]
        else:
            if started and fill_run < max_fill:
                final_values[i] = last_value
                has_value[i] = True
                is_filled[i] = True
                fill_run += 1
            else:
                final_values[i] = None
                has_value[i] = False
                # don't reset started; but fill_run stays beyond max_fill
                # once we exceed max_fill, further intervals have no value until next real reading
                # we need to keep track: once fill_run >= max_fill, no more filling until a real value resets it
                # but "started" should remain true in concept, though no value for these intervals

    # alarm calculation
    alarms = [False] * count
    alarm_state = False
    for i in range(count):
        if has_value[i]:
            val = final_values[i]
            if not alarm_state:
                if val >= alarm_on:
                    alarm_state = True
            else:
                if val < alarm_off:
                    alarm_state = False
        alarms[i] = alarm_state

    # summary: percentile of interval values that are NOT filled and have a value (i.e. original readings-based)
    summary_values = []
    for i in range(count):
        if has_value[i] and not is_filled[i]:
            summary_values.append(final_values[i])

    summary = None
    if summary_values:
        vals_sorted = sorted(summary_values)
        n = len(vals_sorted)
        pos = math.ceil(percentile * n / 100)
        if pos < 1:
            pos = 1
        if pos > n:
            pos = n
        summary = vals_sorted[pos - 1]

    intervals_out = []
    for i in range(count):
        label = start + (i + 1) * width
        val = final_values[i]
        intervals_out.append({
            "label": label,
            "readings": interval_counts[i],
            "value": val if val is not None else None,
            "alarm": alarms[i]
        })

    return {
        "intervals": intervals_out,
        "summary": summary
    }
