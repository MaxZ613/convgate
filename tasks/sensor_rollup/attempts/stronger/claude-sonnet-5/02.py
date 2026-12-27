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

    # Step 1: dedupe by time, keep highest received, tie -> first in list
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
            # if equal, keep the first in list (smaller idx), so do nothing
            # if rec < cur_rec, do nothing

    selected = [v[2] for v in best.values()]

    # remove suspect
    selected = [r for r in selected if not r["suspect"]]

    # Step 2: assign to intervals
    # interval i: (start + i*width, start + (i+1)*width], label = start+(i+1)*width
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

    # Step 3: compute median value per interval (before fill)
    raw_values = []
    for vals in interval_readings:
        if len(vals) == 0:
            raw_values.append(None)
        else:
            sv = sorted(vals)
            n = len(sv)
            if n % 2 == 1:
                median = sv[n // 2]
            else:
                median = sv[n // 2 - 1]
            raw_values.append(median)

    # Step 4: fill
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
                # once we stop filling, last_value stays but fill_count maxed
                # but we need to keep track: once exceeded, all subsequent fail until new reading
                # ensure fill_count doesn't reset improperly
                if last_value is not None:
                    fill_count = max_fill + 1  # lock out further fills

    # Step 5: alarm
    alarms = [False] * count
    alarm_state = False
    for i in range(count):
        v = final_values[i]
        if v is not None:
            if alarm_state:
                if v < alarm_off:
                    alarm_state = False
            else:
                if v >= alarm_on:
                    alarm_state = True
        alarms[i] = alarm_state

    # Step 6: summary - only non-filled intervals with values
    summary_values = []
    for i in range(count):
        if final_values[i] is not None and not is_filled[i]:
            summary_values.append(final_values[i])

    summary = None
    if len(summary_values) > 0:
        sv = sorted(summary_values)
        n = len(sv)
        pos = math.ceil(percentile * n / 100)
        if pos < 1:
            pos = 1
        if pos > n:
            pos = n
        summary = sv[pos - 1]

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
