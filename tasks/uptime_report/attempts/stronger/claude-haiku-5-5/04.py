from datetime import datetime, timedelta


def _parse(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M")


def _minute_index(dt, base):
    return int((dt - base).total_seconds() // 60)


def solve(data):
    first_month = data["first_month"]
    months = int(data["months"])
    reports = data.get("reports", [])
    quorum = int(data["quorum"])
    join_gap = int(data["join_gap"])
    min_length = int(data["min_length"])
    maintenance = data.get("maintenance", [])
    notice = int(data["notice"])
    allowance = int(data["allowance"])

    fy, fm = map(int, first_month.split("-"))

    # Month boundaries as datetimes.
    month_starts = []
    y, m = fy, fm
    for _ in range(months):
        month_starts.append(datetime(y, m, 1))
        m += 1
        if m > 12:
            m = 1
            y += 1
    end_limit_dt = datetime(y, m, 1)  # exclusive end of report period
    base = month_starts[0]
    total_minutes = _minute_index(end_limit_dt, base)

    # Build per-probe coverage intervals in minute indices (inclusive start, exclusive end).
    # Clip to report period is not needed for incidents (computed over all time),
    # but incidents are computed over all time, so use full range.
    # Work with absolute minute indices relative to a global base to handle reports outside range.
    # Use a sweep over events.
    events = []
    probe_intervals = {}
    for r in reports:
        s = _minute_index(_parse(r["start"]), base)
        e = _minute_index(_parse(r["end"]), base) + 1  # inclusive end -> exclusive
        probe_intervals.setdefault(r["probe"], []).append((s, e))

    # Merge intervals per probe so each probe counts once per minute.
    coverage_events = []
    for probe, ivs in probe_intervals.items():
        ivs.sort()
        merged = []
        for s, e in ivs:
            if merged and s <= merged[-1][1]:
                if e > merged[-1][1]:
                    merged[-1][1] = e
            else:
                merged.append([s, e])
        for s, e in merged:
            coverage_events.append((s, 1))
            coverage_events.append((e, -1))

    # Sweep to find bad stretches [start, end) where count >= quorum.
    coverage_events.sort(key=lambda x: (x[0], x[1]))
    stretches = []
    count = 0
    i = 0
    n = len(coverage_events)
    cur_start = None
    while i < n:
        pos = coverage_events[i][0]
        while i < n and coverage_events[i][0] == pos:
            count += coverage_events[i][1]
            i += 1
        if count >= quorum and cur_start is None:
            cur_start = pos
        elif count < quorum and cur_start is not None:
            stretches.append([cur_start, pos])
            cur_start = None

    # Merge stretches into incidents with join_gap.
    incidents = []
    for s, e in stretches:
        if incidents and s - incidents[-1][1] <= join_gap:
            incidents[-1][1] = max(incidents[-1][1], e)
        else:
            incidents.append([s, e])

    # Discard short incidents.
    incidents = [[s, e] for s, e in incidents if e - s >= min_length]

    # Maintenance: valid windows.
    excused_flags = {}  # per-month list of minute indices excused (set)
    valid_windows = []
    notice_delta = timedelta(hours=notice)
    for w in maintenance:
        st = _parse(w["start"])
        en = _parse(w["end"])
        ann = _parse(w["announced"])
        if st - ann >= notice_delta:
            valid_windows.append((_minute_index(st, base), _minute_index(en, base)))

    # Merge valid windows into union of minute ranges.
    valid_windows.sort()
    merged_w = []
    for s, e in valid_windows:
        if merged_w and s <= merged_w[-1][1]:
            if e > merged_w[-1][1]:
                merged_w[-1][1] = e
        else:
            merged_w.append([s, e])

    # Per-month computations.
    def month_index_range(idx):
        # returns (start_idx, end_idx) of month number idx (0-based) in minute indices
        ms = _minute_index(month_starts[idx], base)
        if idx + 1 < len(month_starts):
            me = _minute_index(month_starts[idx + 1], base)
        else:
            me = total_minutes
        return ms, me

    def overlap(a, b, c, d):
        lo = max(a, c)
        hi = min(b, d)
        return max(0, hi - lo)

    results = []
    total_service = 0
    total_down = 0
    for idx in range(months):
        ms, me = month_index_range(idx)
        month_len = me - ms

        # Excused minutes in this month: union of valid windows within month, earliest allowance.
        excused_count = 0
        excused_end_limit = None
        # Collect excused minute intervals in this month in order.
        ex_intervals = []
        for s, e in merged_w:
            lo = max(s, ms)
            hi = min(e, me)
            if lo < hi:
                ex_intervals.append((lo, hi))
        total_ex_available = sum(hi - lo for lo, hi in ex_intervals)
        excused_count = min(total_ex_available, allowance)

        # Determine set of excused minutes: earliest `excused_count` minutes among ex_intervals.
        # Compute the boundary position so that minutes before it (within ex) are excused.
        excused_intervals = []
        remaining = excused_count
        for lo, hi in ex_intervals:
            if remaining <= 0:
                break
            take = min(hi - lo, remaining)
            excused_intervals.append((lo, lo + take))
            remaining -= take

        service_time = month_len - excused_count

        # Down time: incident minutes within the month, excluding excused minutes.
        down = 0
        inc_count = 0
        for s, e in incidents:
            if ms <= s < me:
                inc_count += 1
            # overlap with month
            ov = overlap(s, e, ms, me)
            if ov:
                # subtract excused overlap within this incident and month
                ex_ov = 0
                for xl, xh in excused_intervals:
                    ex_ov += overlap(s, e, xl, xh)
                down += ov - ex_ov

        total_service += service_time
        total_down += down

        if service_time > 0:
            avail = (service_time - down) * 100000 // service_time
        else:
            avail = None

        results.append({
            "month": month_starts[idx].strftime("%Y-%m"),
            "incidents": inc_count,
            "excused": excused_count,
            "down": down,
            "availability": avail,
        })

    if total_service > 0:
        overall = (total_service - total_down) * 100000 // total_service
    else:
        overall = None

    return {"months": results, "overall": overall}
