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
            recv, i, _ = best[t]
            if r["received"] > recv:
                best[t] = (r["received"], idx, r)
            # if equal received, keep the first one (smaller idx), do nothing since idx increases

    selected = [v[2] for v in best.values() if not v[2]["suspect"]]

    # Assign to intervals
    interval_readings = [[] for _ in range(count)]
    for r in selected:
        t = r["time"]
        if t < start:
            continue
        offset = t - start
        if offset < 0:
            continue
        idx = offset // width
        if idx >= count:
            continue
        interval_readings[idx].append(r["value"])

    # Compute median per interval
    def median_lower(values):
        s = sorted(values)
        n = len(s)
        if n % 2 == 1:
            return s[n // 2]
        else:
            return s[n // 2 - 1]

    raw_values = []  # value before fill, None if no readings
    for vals in interval_readings:
        if vals:
            raw_values.append(median_lower(vals))
        else:
            raw_values.append(None)

    # Fill intervals
    final_values = [None] * count
    is_filled = [False] * count
    i = 0
    last_real_value = None
    fill_count = 0
    for i in range(count):
        if raw_values[i] is not None:
            final_values[i] = raw_values[i]
            is_filled[i] = False
            last_real_value = raw_values[i]
            fill_count = 0
        else:
            if last_real_value is not None and fill_count < max_fill:
                final_values[i] = last_real_value
                is_filled[i] = True
                fill_count += 1
            else:
                final_values[i] = None
                is_filled[i] = False

    # Alarm computation
    alarms = [False] * count
    alarm_state = False
    for i in range(count):
        val = final_values[i]
        if val is not None:
            if not alarm_state:
                if val >= alarm_on:
                    alarm_state = True
            else:
                if val < alarm_off:
                    alarm_state = False
        alarms[i] = alarm_state

    # Build intervals output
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

    # Summary: percentile of non-filled, non-null values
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
