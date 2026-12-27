def solve(data):
    from datetime import datetime
    from collections import defaultdict

    def parse_time(s):
        dt = datetime.strptime(s, "%Y-%m-%d %H:%M")
        epoch = datetime(2000, 1, 1, 0, 0)
        return int((dt - epoch).total_seconds() // 60)

    def parse_month_str(s):
        y, m = s.split('-')
        return int(y), int(m)

    def month_start_end(year, month):
        epoch = datetime(2000, 1, 1, 0, 0)
        start = datetime(year, month, 1, 0, 0)
        if month == 12:
            end = datetime(year + 1, 1, 1, 0, 0)
        else:
            end = datetime(year, month + 1, 1, 0, 0)
        s = int((start - epoch).total_seconds() // 60)
        e = int((end - epoch).total_seconds() // 60)
        return s, e

    # Build list of months
    first_year, first_month_num = parse_month_str(data['first_month'])
    num_months = data['months']
    months = []
    for i in range(num_months):
        total_m = first_month_num + i
        y = first_year + (total_m - 1) // 12
        m = (total_m - 1) % 12 + 1
        months.append((y, m))

    quorum = data['quorum']
    join_gap = data['join_gap']
    min_length = data['min_length']

    # Per-probe intervals, merged
    probe_intervals = defaultdict(list)
    for r in data['reports']:
        p = r['probe']
        s = parse_time(r['start'])
        e = parse_time(r['end'])
        probe_intervals[p].append((s, e))

    # Build sweep line events
    time_deltas = defaultdict(int)
    for p, intervals in probe_intervals.items():
        intervals.sort()
        merged = []
        for s, e in intervals:
            if merged and s <= merged[-1][1] + 1:
                merged[-1] = (merged[-1][0], max(merged[-1][1], e))
            else:
                merged.append([s, e])
        for s, e in merged:
            time_deltas[s] += 1
            time_deltas[e + 1] -= 1

    # Find bad stretches
    sorted_times = sorted(time_deltas.keys())
    current_count = 0
    bad_segments = []
    prev_t = None

    for t in sorted_times:
        if prev_t is not None and current_count >= quorum:
            bad_segments.append((prev_t, t - 1))
        current_count += time_deltas[t]
        prev_t = t

    # Merge adjacent bad segments
    if bad_segments:
        merged_bad = [list(bad_segments[0])]
        for s, e in bad_segments[1:]:
            if s <= merged_bad[-1][1] + 1:
                merged_bad[-1][1] = max(merged_bad[-1][1], e)
            else:
                merged_bad.append([s, e])
    else:
        merged_bad = []

    # Join stretches with gap <= join_gap
    if merged_bad:
        joined = [list(merged_bad[0])]
        for s, e in merged_bad[1:]:
            gap = s - joined[-1][1] - 1
            if gap <= join_gap:
                joined[-1][1] = max(joined[-1][1], e)
            else:
                joined.append([s, e])
    else:
        joined = []

    # Filter by min_length
    incidents = [(s, e) for s, e in joined if (e - s + 1) >= min_length]

    # Maintenance windows
    notice = data['notice']  # hours
    allowance = data['allowance']  # minutes per month

    valid_windows = []
    for w in data['maintenance']:
        ws = parse_time(w['start'])
        we = parse_time(w['end'])  # covers [ws, we-1] inclusive minutes
        wa = parse_time(w['announced'])
        if wa + notice * 60 <= ws:
            valid_windows.append((ws, we - 1))  # inclusive

    # Sort valid windows by start for easier processing
    valid_windows.sort()

    month_results = []
    total_service = 0
    total_down = 0

    for (y, m) in months:
        ms, me = month_start_end(y, m)  # [ms, me) minute range

        # Find valid window intervals in this month
        window_intervals = []
        for ws, we in valid_windows:
            lo = max(ws, ms)
            hi = min(we, me - 1)
            if lo <= hi:
                window_intervals.append((lo, hi))

        # Merge window intervals
        window_intervals.sort()
        merged_windows = []
        for lo, hi in window_intervals:
            if merged_windows and lo <= merged_windows[-1][1] + 1:
                merged_windows[-1] = (merged_windows[-1][0], max(merged_windows[-1][1], hi))
            else:
                merged_windows.append([lo, hi])

        # Take earliest `allowance` minutes as excused
        excused_intervals = []
        remaining = allowance
        for lo, hi in merged_windows:
            if remaining <= 0:
                break
            count = hi - lo + 1
            take = min(count, remaining)
            excused_intervals.append((lo, lo + take - 1))
            remaining -= take

        excused_count = sum(hi - lo + 1 for lo, hi in excused_intervals)
        service_time = (me - ms) - excused_count

        # Compute down time: incident minutes in month that are not excused
        down_minutes = 0
        for inc_s, inc_e in incidents:
            lo = max(inc_s, ms)
            hi = min(inc_e, me - 1)
            if lo > hi:
                continue
            # Subtract excused intervals from [lo, hi]
            current = lo
            for ex_lo, ex_hi in excused_intervals:
                if ex_lo > hi:
                    break
                if ex_hi < current:
                    continue
                if ex_lo > current:
                    down_minutes += ex_lo - current
                current = max(current, ex_hi + 1)
                if current > hi:
                    break
            if current <= hi:
                down_minutes += hi - current + 1

        # Count incidents starting in this month
        inc_count = sum(1 for inc_s, inc_e in incidents if ms <= inc_s < me)

        if service_time == 0:
            avail = None
        else:
            avail = int((service_time - down_minutes) * 100000 // service_time)

        month_results.append({
            "month": f"{y:04d}-{m:02d}",
            "incidents": inc_count,
            "excused": excused_count,
            "down": down_minutes,
            "availability": avail
        })

        total_service += service_time
        total_down += down_minutes

    if total_service == 0:
        overall = None
    else:
        overall = int((total_service - total_down) * 100000 // total_service)

    return {
        "months": month_results,
        "overall": overall
    }
