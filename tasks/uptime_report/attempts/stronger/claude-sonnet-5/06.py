def solve(data):
    from datetime import datetime, timedelta

    def parse(t):
        return datetime.strptime(t, "%Y-%m-%d %H:%M")

    first_month = data["first_month"]
    months_n = data["months"]
    reports = data["reports"]
    quorum = data["quorum"]
    join_gap = data["join_gap"]
    min_length = data["min_length"]
    maintenance = data["maintenance"]
    notice = data["notice"]
    allowance = data["allowance"]

    fy, fm = map(int, first_month.split("-"))

    month_starts = []
    for i in range(months_n):
        y = fy + (fm - 1 + i) // 12
        m = (fm - 1 + i) % 12 + 1
        month_starts.append((y, m))

    def month_start_dt(y, m):
        return datetime(y, m, 1)

    def add_month(y, m):
        if m == 12:
            return y + 1, 1
        return y, m + 1

    month_bounds = []
    for (y, m) in month_starts:
        s = month_start_dt(y, m)
        ny, nm = add_month(y, m)
        e = month_start_dt(ny, nm)
        month_bounds.append((s, e))

    overall_start = month_bounds[0][0]
    overall_end = month_bounds[-1][1]

    # Build events for quorum counting using sweep over minutes using interval counting
    # Use coordinate compression with delta counts at minute boundaries
    events = {}
    for r in reports:
        s = parse(r["start"])
        e = parse(r["end"])
        # covers minutes s..e inclusive -> as [s, e+1min)
        e_excl = e + timedelta(minutes=1)
        events[s] = events.get(s, 0) + 1
        events[e_excl] = events.get(e_excl, 0) - 1

    if not events:
        bad_minutes = []
    else:
        times = sorted(events.keys())
        bad_stretches = []  # list of (start,end_excl) minute stretches where count>=quorum
        current_count = 0
        stretch_start = None
        for i, t in enumerate(times):
            current_count += events[t]
            next_t = times[i+1] if i+1 < len(times) else None
            if current_count >= quorum:
                if stretch_start is None:
                    stretch_start = t
            else:
                if stretch_start is not None:
                    bad_stretches.append((stretch_start, t))
                    stretch_start = None
        # stretch_start should be None at end since count returns to 0
        bad_minutes = bad_stretches

    # Now join stretches into incidents based on join_gap (in minutes)
    # bad_minutes is list of (start, end_excl) sorted by start already (since times sorted)
    incidents = []
    if bad_minutes:
        bad_minutes.sort()
        cur_start, cur_end = bad_minutes[0]
        for (s, e) in bad_minutes[1:]:
            gap = (s - cur_end).total_seconds() / 60
            if gap <= join_gap:
                # merge
                if e > cur_end:
                    cur_end = e
            else:
                incidents.append((cur_start, cur_end))
                cur_start, cur_end = s, e
        incidents.append((cur_start, cur_end))

    # discard incidents shorter than min_length
    # incident length in minutes = (end_excl - start) in minutes
    filtered_incidents = []
    for (s, e) in incidents:
        length = int((e - s).total_seconds() / 60)
        if length >= min_length:
            filtered_incidents.append((s, e))

    # Maintenance: valid windows
    valid_windows = []
    for w in maintenance:
        s = parse(w["start"])
        e = parse(w["end"])
        ann = parse(w["announced"])
        if ann <= s - timedelta(hours=notice):
            valid_windows.append((s, e))

    # For each month, compute excused minutes (up to allowance, earliest first)
    # Build list of excused minute intervals per month by intersecting valid windows with month bounds
    # Then take earliest `allowance` minutes overall in that month across all windows (sorted by time, merged if needed? windows may overlap)
    # We need distinct minutes - overlapping windows shouldn't double count
    # Build minute-level intervals via sweep similar to above, merging overlapping valid windows into stretches
    
    results = []
    total_service = 0
    total_down = 0

    # Precompute merged valid maintenance intervals (merge overlaps) to get distinct minutes
    merged_windows = []
    if valid_windows:
        valid_windows.sort()
        cur_s, cur_e = valid_windows[0]
        for (s, e) in valid_windows[1:]:
            if s <= cur_e:
                if e > cur_e:
                    cur_e = e
            else:
                merged_windows.append((cur_s, cur_e))
                cur_s, cur_e = s, e
        merged_windows.append((cur_s, cur_e))

    for idx, (y, m) in enumerate(month_starts):
        mstart, mend = month_bounds[idx]
        month_total_minutes = int((mend - mstart).total_seconds() / 60)

        # incidents whose first minute lies in this month
        inc_count = 0
        down_minutes = 0
        for (s, e) in filtered_incidents:
            if mstart <= s < mend:
                inc_count += 1
            # compute overlap with month for down time
            ov_s = max(s, mstart)
            ov_e = min(e, mend)
            if ov_e > ov_s:
                down_minutes += int((ov_e - ov_s).total_seconds() / 60)

        # excused minutes: intersect merged_windows with month, collect minute intervals in order, take first `allowance` minutes
        # gather intervals clipped to month, sorted by start (merged_windows already sorted and non-overlapping)
        clipped = []
        for (s, e) in merged_windows:
            ov_s = max(s, mstart)
            ov_e = min(e, mend)
            if ov_e > ov_s:
                clipped.append((ov_s, ov_e))
        clipped.sort()

        excused = 0
        remaining_allowance = allowance
        excused_intervals = []
        for (s, e) in clipped:
            length = int((e - s).total_seconds() / 60)
            if remaining_allowance <= 0:
                break
            take = min(length, remaining_allowance)
            excused += take
            remaining_allowance -= take
            if take > 0:
                excused_intervals.append((s, s + timedelta(minutes=take)))

        service_time = month_total_minutes - excused

        # down time = part of down_minutes that lies in service time (i.e., not in excused intervals)
        # need to recompute down time properly: down time is overlap of incidents with (month minus excused minutes)
        # Since excused minutes are maintenance minutes, and incidents are based on reports (independent of maintenance)
        # they could overlap. Need actual down time = minutes in incidents AND in month AND NOT excused.
        
        # Build excused minute set as intervals (already have excused_intervals, sorted, non-overlapping since clipped are from merged non-overlapping)
        # Compute down minutes within month excluding excused intervals
        actual_down = 0
        for (s, e) in filtered_incidents:
            ov_s = max(s, mstart)
            ov_e = min(e, mend)
            if ov_e <= ov_s:
                continue
            # subtract excused intervals overlap
            seg_start = ov_s
            seg_end = ov_e
            total_seg = int((seg_end - seg_start).total_seconds() / 60)
            overlap_with_excused = 0
            for (es, ee) in excused_intervals:
                o_s = max(seg_start, es)
                o_e = min(seg_end, ee)
                if o_e > o_s:
                    overlap_with_excused += int((o_e - o_s).total_seconds() / 60)
            actual_down += total_seg - overlap_with_excused

        down_time = actual_down

        total_service += service_time
        total_down += down_time

        if service_time > 0:
            avail = (service_time - down_time) * 100000 // service_time
        else:
            avail = None

        results.append({
            "month": f"{y:04d}-{m:02d}",
            "incidents": inc_count,
            "excused": excused,
            "down": down_time,
            "availability": avail
        })

    if total_service > 0:
        overall = (total_service - total_down) * 100000 // total_service
    else:
        overall = None

    return {"months": results, "overall": overall}
