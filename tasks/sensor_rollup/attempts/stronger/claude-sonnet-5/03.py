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

    # Step 1: resolve duplicates by time - keep highest received, tie -> first in list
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

    # Step 2: remove suspect
    selected = []
    for t, (rec, idx, r) in best.items():
        if not r["suspect"]:
            selected.append(r)

    # Step 3: assign to intervals
    # interval i covers (start + i*width, start + (i+1)*width]
    interval_readings = [[] for _ in range(count)]
    for r in selected:
        t = r["time"]
        if t <= start:
            continue
        offset = t - start
        # interval index: offset in (i*width, (i+1)*width]
        i = (offset - 1) // width
        if 0 <= i < count:
            interval_readings[i].append(r["value"])

    # Step 4: compute median per interval (before fill)
    raw_values = [None] * count
    raw_counts = [0] * count
    for i in range(count):
        vals = interval_readings[i]
        raw_counts[i] = len(vals)
        if vals:
            vals_sorted = sorted(vals)
            n = len(vals_sorted)
            if n % 2 == 1:
                median = vals_sorted[n // 2]
            else:
                median = vals_sorted[n // 2 - 1]
            raw_values[i] = median

    # Step 5: fill
    final_values = [None] * count
    filled_flag = [False] * count
    i = 0
    last_value = None
    fill_run = 0
    first_seen = False
    for i in range(count):
        if raw_values[i] is not None:
            final_values[i] = raw_values[i]
            last_value = raw_values[i]
            fill_run = 0
            first_seen = True
        else:
            if first_seen and fill_run < max_fill:
                final_values[i] = last_value
                filled_flag[i] = True
                fill_run += 1
            else:
                final_values[i] = None

    # Step 6: alarm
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

    # Step 7: summary - values not filled and not null
    summary_values = []
    for i in range(count):
        if final_values[i] is not None and not filled_flag[i]:
            summary_values.append(final_values[i])

    summary = None
    if summary_values:
        summary_values.sort()
        n = len(summary_values)
        pos = math.ceil(percentile * n / 100)
        if pos < 1:
            pos = 1
        if pos > n:
            pos = n
        summary = summary_values[pos - 1]

    intervals_out = []
    for i in range(count):
        label = start + (i + 1) * width
        readings_count = 0 if filled_flag[i] else raw_counts[i]
        intervals_out.append({
            "label": label,
            "readings": readings_count,
            "value": final_values[i],
            "alarm": alarms[i]
        })

    return {"intervals": intervals_out, "summary": summary}
