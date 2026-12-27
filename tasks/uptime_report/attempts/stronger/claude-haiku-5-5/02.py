from datetime import datetime, timedelta

def _parse(t):
    return datetime.strptime(t, "%Y-%m-%d %H:%M")

def _fmt_month(y, m):
    return f"{y:04d}-{m:02d}"

def solve(data):
    first_month = data["first_month"]
    months_n = data["months"]
    fy, fm = int(first_month[:4]), int(first_month[5:7])

    # Month boundaries as minute indices from epoch base
    base = datetime(2000, 1, 1)

    def minute_idx(dt):
        return int((dt - base).total_seconds() // 60)

    month_list = []
    y, m = fy, fm
    for _ in range(months_n):
        month_list.append((y, m))
        m += 1
        if m > 12:
            m = 1
            y += 1

    month_bounds = []
    for (y, m) in month_list:
        s = datetime(y, m, 1)
        if m == 12:
            e = datetime(y + 1, 1, 1)
        else:
            e = datetime(y, m + 1, 1)
        month_bounds.append((minute_idx(s), minute_idx(e)))

    lo = month_bounds[0][0]
    hi = month_bounds[-1][1]

    # Build per-probe coverage: count of probes covering each minute via sweep
    events = {}
    per_probe = {}
    for r in data["reports"]:
        per_probe.setdefault(r["probe"], []).append(
            (minute_idx(_parse(r["start"])), minute_idx(_parse(r["end"])) + 1)
        )
    # Merge each probe's intervals so a probe counts once per minute
    for p, ivs in per_probe.items():
        ivs.sort()
        merged = []
        for s, e in ivs:
            if merged and s <= merged[-1][1]:
                if e > merged[-1][1]:
                    merged[-1][1] = e
            else:
                merged.append([s, e])
        for s, e in merged:
            events[s] = events.get(s, 0) + 1
            events[e] = events.get(e, 0) - 1

    quorum = data["quorum"]
    # Bad stretches: intervals where count >= quorum
    stretches = []
    keys = sorted(events)
    count = 0
    cur_start = None
    for i, k in enumerate(keys):
        prev_count = count
        count += events[k]
        if prev_count < quorum <= count:
            cur_start = k
        elif prev_count >= quorum > count:
            if cur_start is not None:
                stretches.append([cur_start, k])  # half-open
            cur_start = None
    # count returns to 0 at end, so all closed

    # Join stretches with gap <= join_gap (gap = start - prev_end)
    join_gap = data["join_gap"]
    incidents = []
    for s, e in stretches:
        if incidents and s - incidents[-1][1] <= join_gap:
            incidents[-1][1] = e
        else:
            incidents.append([s, e])

    min_length = data["min_length"]
    incidents = [inc for inc in incidents if inc[1] - inc[0] >= min_length]

    # Maintenance
    notice = data["notice"]
    valid = []
    for w in data["maintenance"]:
        ws = minute_idx(_parse(w["start"]))
        we = minute_idx(_parse(w["end"]))
        wa = minute_idx(_parse(w["announced"]))
        if ws - wa >= notice * 60:
            valid.append((ws, we))
    valid.sort()
    mvm = []
    for s, e in valid:
        if mvm and s <= mvm[-1][1]:
            if e > mvm[-1][1]:
                mvm[-1][1] = e
        else:
            mvm.append([s, e])

    allowance = data["allowance"]

    def overlap(a, b, c, d):
        return max(0, min(b, d) - max(a, c))

    result_months = []
    tot_service = 0
    tot_down = 0
    for idx, (y, m) in enumerate(month_list):
        ms, me = month_bounds[idx]
        total_minutes = me - ms

        # Excused minutes in month: union of maintenance intersected with month
        excused_intervals = []
        for s, e in mvm:
            a, b = max(s, ms), min(e, me)
            if a < b:
                excused_intervals.append((a, b))
        raw_excused = sum(b - a for a, b in excused_intervals)
        excused = min(raw_excused, allowance)

        # Determine excused minutes: earliest `allowance` of them
        excused_set_len = excused
        # Compute the excused stretch as earliest `excused` minutes of the union
        excused_ranges = []
        remaining = excused_set_len
        for a, b in excused_intervals:
            if remaining <= 0:
                break
            take = min(b - a, remaining)
            excused_ranges.append((a, a + take))
            remaining -= take

        service = total_minutes - excused

        # Down time: incident minutes within month, excluding excused minutes
        down_raw = 0
        for s, e in incidents:
            down_raw += overlap(s, e, ms, me)
        # Subtract excused minutes that are inside incidents
        excused_in_inc = 0
        for a, b in excused_ranges:
            for s, e in incidents:
                excused_in_inc += overlap(a, b, s, e)
        down = down_raw - excused_in_inc

        inc_count = sum(1 for s, e in incidents if ms <= s < me)

        if service > 0:
            avail = (service - down) * 100000 // service
        else:
            avail = None

        tot_service += service
        tot_down += down
        result_months.append({
            "month": _fmt_month(y, m),
            "incidents": inc_count,
            "excused": excused,
            "down": down,
            "availability": avail,
        })

    if tot_service > 0:
        overall = (tot_service - tot_down) * 100000 // tot_service
    else:
        overall = None

    return {"months": result_months, "overall": overall}
