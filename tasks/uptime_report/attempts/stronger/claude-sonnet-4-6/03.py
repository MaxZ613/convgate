def solve(data):
    from datetime import datetime
    from itertools import groupby
    from calendar import monthrange
    from collections import defaultdict

    def parse_time(s):
        dt = datetime.strptime(s, "%Y-%m-%d %H:%M")
        epoch = datetime(2000, 1, 1, 0, 0)
        return int((dt - epoch).total_seconds() // 60)

    def get_month_range(ym_str):
        year, month = int(ym_str[:4]), int(ym_str[5:7])
        days = monthrange(year, month)[1]
        epoch = datetime(2000, 1, 1, 0, 0)
        start_dt = datetime(year, month, 1, 0, 0)
        start_m = int((start_dt - epoch).total_seconds() // 60)
        return start_m, start_m + days * 1440  # [start, end)

    def next_month(ym_str):
        year, month = int(ym_str[:4]), int(ym_str[5:7])
        month += 1
        if month > 12:
            month, year = 1, year + 1
        return f"{year:04d}-{month:02d}"

    def merge_intervals(intervals):
        """Merge [s,e] inclusive intervals."""
        if not intervals:
            return []
        intervals = sorted(intervals)
        merged = [list(intervals[0])]
        for s, e in intervals[1:]:
            if s <= merged[-1][1] + 1:
                if e > merged[-1][1]:
                    merged[-1][1] = e
            else:
                merged.append([s, e])
        return [tuple(x) for x in merged]

    def subtract_intervals(base, subtract):
        """Subtract sorted inclusive intervals in subtract from sorted inclusive intervals in base."""
        result = []
        si = 0
        n_sub = len(subtract)
        for s, e in base:
            cur = s
            # find first subtract interval that could overlap [s, e]
            j = si
            while j < n_sub and subtract[j][1] < s:
                j += 1
            si = j  # optimization: not perfect but subtract is sorted
            j2 = j
            while j2 < n_sub and subtract[j2][0] <= e:
                ws, we = subtract[j2]
                if ws > cur:
                    result.append((cur, ws - 1))
                if we + 1 > cur:
                    cur = we + 1
                j2 += 1
            if cur <= e:
                result.append((cur, e))
        return result

    # Build months list
    months_list = []
    cur_month = data["first_month"]
    for _ in range(data["months"]):
        months_list.append(cur_month)
        cur_month = next_month(cur_month)

    quorum = data["quorum"]
    join_gap = data["join_gap"]
    min_length = data["min_length"]
    notice_minutes = data["notice"] * 60
    allowance = data["allowance"]

    # === Find bad minute stretches ===
    probe_reports = defaultdict(list)
    for r in data["reports"]:
        s = parse_time(r["start"])
        e = parse_time(r["end"])
        probe_reports[r["probe"]].append((s, e))

    all_events = []
    for probe, ivals in probe_reports.items():
        merged = merge_intervals(ivals)
        for s, e in merged:
            all_events.append((s, +1))
            all_events.append((e + 1, -1))

    bad_stretches = []
    if all_events:
        all_events.sort()
        grouped_events = []
        for t, grp in groupby(all_events, key=lambda x: x[0]):
            delta = sum(d for _, d in grp)
            grouped_events.append((t, delta))

        count = 0
        current_bad_start = None

        for i, (t, delta) in enumerate(grouped_events):
            count += delta
            if i + 1 < len(grouped_events):
                next_t = grouped_events[i + 1][0]
                seg_start, seg_end = t, next_t - 1
                if seg_start <= seg_end:
                    if count >= quorum:
                        if current_bad_start is None:
                            current_bad_start = seg_start
                    else:
                        if current_bad_start is not None:
                            bad_stretches.append((current_bad_start, seg_start - 1))
                            current_bad_start = None
            else:
                # Last event group
                if current_bad_start is not None:
                    bad_stretches.append((current_bad_start, t - 1))
                    current_bad_start = None

    # === Join stretches and form incidents ===
    bad_stretches.sort()
    incidents = []
    if bad_stretches:
        cur_inc = list(bad_stretches[0])
        for s, e in bad_stretches[1:]:
            if s - cur_inc[1] - 1 <= join_gap:
                cur_inc[1] = max(cur_inc[1], e)
            else:
                incidents.append(tuple(cur_inc))
                cur_inc = [s, e]
        incidents.append(tuple(cur_inc))

    # === Discard short incidents ===
    incidents = [(s, e) for s, e in incidents if e - s + 1 >= min_length]

    # === Process valid maintenance windows ===
    valid_windows = []
    for w in data["maintenance"]:
        ws = parse_time(w["start"])
        we = parse_time(w["end"])
        wa = parse_time(w["announced"])
        if ws - wa >= notice_minutes:
            valid_windows.append((ws, we))  # [ws, we)

    valid_windows.sort()
    merged_valid = []
    for ws, we in valid_windows:
        if merged_valid and ws < merged_valid[-1][1]:
            prev_ws, prev_we = merged_valid[-1]
            merged_valid[-1] = (prev_ws, max(prev_we, we))
        else:
            merged_valid.append((ws, we))

    # Convert to inclusive intervals
    merged_valid_inc = [(ws, we - 1) for ws, we in merged_valid if ws < we]

    # === Compute per-month stats ===
    month_results = []
    total_service = 0
    total_down = 0

    for ym in months_list:
        ms, me = get_month_range(ym)
        month_minutes = me - ms

        # Clip valid windows to month
        month_windows = []
        for ws, we in merged_valid_inc:
            cs, ce = max(ws, ms), min(we, me - 1)
            if cs <= ce:
                month_windows.append((cs, ce))

        # Take first `allowance` minutes
        excused_intervals = []
        excused_count = 0
        for cs, ce in month_windows:
            dur = ce - cs + 1
            if excused_count + dur <= allowance:
                excused_intervals.append((cs, ce))
                excused_count += dur
            else:
                rem = allowance - excused_count
                if rem > 0:
                    excused_intervals.append((cs, cs + rem - 1))
                    excused_count = allowance
                break

        service_time = month_minutes - excused_count

        # Find down intervals in month
        down_intervals = []
        incidents_in_month = 0
        for s, e in incidents:
            if ms <= s < me:
                incidents_in_month += 1
            cs, ce = max(s, ms), min(e, me - 1)
            if cs <= ce:
                down_intervals.append((cs, ce))

        # Subtract excused from down
        actual_down = subtract_intervals(down_intervals, excused_intervals)
        down_time = sum(e - s + 1 for s, e in actual_down)

        avail = None
        if service_time > 0:
            avail = (service_time - down_time) * 100000 // service_time

        month_results.append({
            "month": ym,
            "incidents": incidents_in_month,
            "excused": excused_count,
            "down": down_time,
            "availability": avail
        })

        total_service += service_time
        total_down += down_time

    overall = None
    if total_service > 0:
        overall = (total_service - total_down) * 100000 // total_service

    return {"months": month_results, "overall": overall}
