from datetime import datetime, timedelta

def solve(data):
    def parse(s):
        return datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]), int(s[11:13]), int(s[14:16]))

    first_month = data["first_month"]
    months_n = data["months"]
    reports = data["reports"]
    quorum = data["quorum"]
    join_gap = data["join_gap"]
    min_length = data["min_length"]
    maintenance = data["maintenance"]
    notice = data["notice"]
    allowance = data["allowance"]

    fy, fm = int(first_month[0:4]), int(first_month[5:7])

    # month boundaries as datetime, list of (start_dt, end_dt_exclusive, "YYYY-MM")
    month_list = []
    y, m = fy, fm
    for i in range(months_n):
        start_dt = datetime(y, m, 1)
        if m == 12:
            ny, nm = y+1, 1
        else:
            ny, nm = y, m+1
        end_dt = datetime(ny, nm, 1)
        month_list.append((start_dt, end_dt, f"{y:04d}-{m:02d}"))
        y, m = ny, nm

    overall_start = month_list[0][0]
    overall_end = month_list[-1][1]

    # Build events for bad minutes using sweep over report intervals
    # Convert each report to minute offsets relative to overall_start, but reports may extend beyond months.
    # We need full timeline for incidents (over all time), not just within months.
    # Use a difference array approach with sweep line on time points (minutes).
    
    if not reports:
        incidents = []
    else:
        events = []  # (minute_start_dt, +1), (minute_end_dt_exclusive, -1)
        for r in reports:
            s = parse(r["start"])
            e = parse(r["end"])
            # end is inclusive, so exclusive end is e + 1 minute
            e_excl = e + timedelta(minutes=1)
            events.append((s, 1))
            events.append((e_excl, -1))
        events.sort(key=lambda x: (x[0], -x[1]))  # process +1 before -1 at same time? Actually need careful order
        # We want: at a given time point, process all deltas; order doesn't matter since we sum them all at same point
        # Build sorted unique times with cumulative sum changes
        from collections import defaultdict
        delta = defaultdict(int)
        for t, d in events:
            delta[t] += d
        times = sorted(delta.keys())
        
        # sweep to find bad minute stretches
        count = 0
        stretches = []  # list of (start_dt, end_dt_exclusive) of bad minute stretches
        cur_stretch_start = None
        prev_time = None
        
        # We process intervals between consecutive times; count is constant in [times[i], times[i+1])
        for i in range(len(times)):
            t = times[i]
            count += delta[t]
            next_t = times[i+1] if i+1 < len(times) else None
            if next_t is None:
                # after last event, count should be 0, nothing more
                if cur_stretch_start is not None:
                    stretches.append((cur_stretch_start, t))
                    cur_stretch_start = None
                break
            if count >= quorum:
                if cur_stretch_start is None:
                    cur_stretch_start = t
            else:
                if cur_stretch_start is not None:
                    stretches.append((cur_stretch_start, t))
                    cur_stretch_start = None
        
        # stretches are in minutes, contiguous bad-minute stretches given as [start, end_excl)
        # join stretches with gap <= join_gap minutes between them
        incidents = []
        if stretches:
            cur_s, cur_e = stretches[0]
            for i in range(1, len(stretches)):
                ns, ne = stretches[i]
                gap_minutes = (ns - cur_e).total_seconds() / 60
                if gap_minutes <= join_gap:
                    cur_e = ne
                else:
                    incidents.append((cur_s, cur_e))
                    cur_s, cur_e = ns, ne
            incidents.append((cur_s, cur_e))
        
        # filter by min_length (incident length in minutes = (end - start) total minutes, end exclusive)
        filtered = []
        for s, e in incidents:
            length = (e - s).total_seconds() / 60
            if length >= min_length:
                filtered.append((s, e))
        incidents = filtered

    # Maintenance: determine valid windows
    valid_windows = []
    for w in maintenance:
        s = parse(w["start"])
        e = parse(w["end"])
        ann = parse(w["announced"])
        # notice hours before start
        required = s - timedelta(hours=notice)
        if ann <= required:
            valid_windows.append((s, e))
    
    # For each month, compute excused minutes (merge valid windows intersected with month, 
    # then take earliest `allowance` of those minutes, limited per month)
    # We need to merge overlapping windows first (within month or globally - overlapping valid windows anywhere)
    # "minutes covered by valid windows are excused" - so union of windows first
    
    # Build global union of valid windows (as minute intervals), sorted
    if valid_windows:
        vw_sorted = sorted(valid_windows)
        merged = []
        cur_s, cur_e = vw_sorted[0]
        for s, e in vw_sorted[1:]:
            if s <= cur_e:
                if e > cur_e:
                    cur_e = e
            else:
                merged.append((cur_s, cur_e))
                cur_s, cur_e = s, e
        merged.append((cur_s, cur_e))
    else:
        merged = []
    
    def minutes_in_range(intervals, range_s, range_e):
        # sum of minutes of intervals (each [s,e) excl) intersected with [range_s, range_e)
        # returns list of (s,e) clipped, in order
        result = []
        for s, e in intervals:
            cs = max(s, range_s)
            ce = min(e, range_e)
            if cs < ce:
                result.append((cs, ce))
        return result
    
    months_out = []
    total_service = 0
    total_down = 0
    
    # precompute incident minute set total down per month by overlapping incidents with month range
    for (m_start, m_end, m_label) in month_list:
        # excused minutes: clip merged windows to this month, take earliest `allowance` minutes
        clipped = minutes_in_range(merged, m_start, m_end)
        # clipped is sorted since merged is sorted and disjoint
        excused = 0
        remaining_allowance = allowance
        for s, e in clipped:
            length = int((e - s).total_seconds() / 60)
            if remaining_allowance <= 0:
                break
            take = min(length, remaining_allowance)
            excused += take
            remaining_allowance -= take
        
        service_time = (m_end - m_start).total_seconds() / 60
        service_time = int(service_time) - excused
        
        # down time: part of service time that lies in incidents
        # need to compute down minutes within month, excluding excused minutes
        # down minutes = minutes in incidents AND in month AND NOT excused
        
        # First compute incident minutes within month (clipped)
        inc_in_month = minutes_in_range(incidents, m_start, m_end)
        
        # Now subtract excused minutes from inc_in_month
        # excused minutes are the earliest `allowance` minutes of clipped (per month)
        excused_intervals = []
        remaining_allowance2 = allowance
        for s, e in clipped:
            if remaining_allowance2 <= 0:
                break
            length = int((e - s).total_seconds() / 60)
            take = min(length, remaining_allowance2)
            if take > 0:
                excused_intervals.append((s, s + timedelta(minutes=take)))
                remaining_allowance2 -= take
        
        # compute down = sum over inc_in_month of (length) - overlap with excused_intervals
        down = 0
        for s, e in inc_in_month:
            length = int((e - s).total_seconds() / 60)
            overlap = 0
            for es, ee in excused_intervals:
                os_ = max(s, es)
                oe_ = min(e, ee)
                if os_ < oe_:
                    overlap += int((oe_ - os_).total_seconds() / 60)
            down += length - overlap
        
        # incidents count: first minute lies in month
        inc_count = 0
        for s, e in incidents:
            if m_start <= s < m_end:
                inc_count += 1
        
        if service_time > 0:
            availability = (service_time - down) * 100000 // service_time
        else:
            availability = None
        
        months_out.append({
            "month": m_label,
            "incidents": inc_count,
            "excused": excused,
            "down": down,
            "availability": availability
        })
        
        total_service += service_time
        total_down += down
    
    if total_service > 0:
        overall = (total_service - total_down) * 100000 // total_service
    else:
        overall = None
    
    return {"months": months_out, "overall": overall}
