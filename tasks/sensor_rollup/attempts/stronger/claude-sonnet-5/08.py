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

    # Step 1: dedupe by time - keep highest received, tie -> first in list
    best = {}  # time -> (received, index, reading)
    for idx, r in enumerate(readings):
        t = r["time"]
        if t not in best:
            best[t] = (r["received"], idx, r)
        else:
            cur_received, cur_idx, cur_r = best[t]
            if r["received"] > cur_received:
                best[t] = (r["received"], idx, r)
            # if equal received, keep the one with smaller idx (first in list)
            # since we process in order, idx increases, so only replace if strictly greater received

    selected = [v[2] for v in best.values()]

    # Step 2: remove suspect
    selected = [r for r in selected if not r["suspect"]]

    # Step 3: assign to intervals
    # interval i covers (start + i*width, start + (i+1)*width]
    interval_readings = [[] for _ in range(count)]

    for r in selected:
        t = r["time"]
        if t <= start:
            continue
        offset = t - start
        # interval index: offset in (i*width, (i+1)*width]
        idx = (offset - 1) // width
        if 0 <= idx < count:
            interval_readings[idx].append(r["value"])

    # Step 4: compute median for each interval
    def lower_median(values):
        s = sorted(values)
        n = len(s)
        if n == 0:
            return None
        if n % 2 == 1:
            return s[n // 2]
        else:
            return s[n // 2 - 1]

    raw_values = []  # value before filling, None if no readings
    for i in range(count):
        vals = interval_readings[i]
        if vals:
            raw_values.append(lower_median(vals))
        else:
            raw_values.append(None)

    # Step 5: fill
    final_values = [None] * count
    is_filled = [False] * count

    last_real_value = None
    fill_count = 0

    for i in range(count):
        if raw_values[i] is not None:
            final_values[i] = raw_values[i]
            last_real_value = raw_values[i]
            fill_count = 0
            is_filled[i] = False
        else:
            if last_real_value is not None and fill_count < max_fill:
                final_values[i] = last_real_value
                fill_count += 1
                is_filled[i] = True
            else:
                final_values[i] = None
                # once we exceed max_fill, no more filling until next real value
                # but we should still consider: if fill_count already at max_fill, we keep None
                # and don't fill further intervals even though last_real_value exists
                # we need to block filling until a new real value appears
                if last_real_value is not None:
                    fill_count += 1  # keep incrementing to prevent going back under max_fill incorrectly
                is_filled[i] = False

    # Step 6: alarm
    alarms = [False] * count
    alarm_state = False
    for i in range(count):
        v = final_values[i]
        if v is not None:
            if not alarm_state and v >= alarm_on:
                alarm_state = True
            elif alarm_state and v < alarm_off:
                alarm_state = False
        alarms[i] = alarm_state

    # Step 7: build intervals output
    intervals_out = []
    for i in range(count):
        label = start + (i + 1) * width
        num_readings = len(interval_readings[i])
        value = final_values[i]
        intervals_out.append({
            "label": label,
            "readings": num_readings,
            "value": value if value is not None else None,
            "alarm": alarms[i]
        })

    # Step 8: summary - percentile of values that are NOT filled and NOT None
    summary_values = []
    for i in range(count):
        if final_values[i] is not None and not is_filled[i]:
            summary_values.append(final_values[i])

    summary = None
    if summary_values:
        s = sorted(summary_values)
        n = len(s)
        pos = math.ceil(percentile * n / 100)
        if pos < 1:
            pos = 1
        if pos > n:
            pos = n
        summary = s[pos - 1]

    return {
        "intervals": intervals_out,
        "summary": summary
    }
