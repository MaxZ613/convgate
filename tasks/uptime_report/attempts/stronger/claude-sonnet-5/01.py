from datetime import datetime, timedelta

def solve(data):
    fmt = "%Y-%m-%d %H:%M"
    
    def parse(t):
        return datetime.strptime(t, fmt)
    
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
    y, m = fy, fm
    for i in range(months_n):
        month_starts.append((y, m))
        m += 1
        if m == 13:
            m = 1
            y += 1
    
    def month_start_dt(y, m):
        return datetime(y, m, 1)
    
    def month_end_dt(y, m):
        if m == 12:
            return datetime(y+1, 1, 1)
        else:
            return datetime(y, m+1, 1)
    
    overall_start = month_start_dt(*month_starts[0])
    overall_end = month_end_dt(*month_starts[-1])
    
    # Build minute-counting using events (sweep line) since ranges could be large but bounded by 7 days per report,
    # at most 60 reports -> use interval counting via sweep line with events at minute granularity but using counts
    
    # Use sweep line with events: at start add 1, at end+1 (exclusive) subtract 1
    events = {}
    for r in reports:
        s = parse(r["start"])
        e = parse(r["end"])
        # inclusive end -> add 1 at e+1 minute
        events[s] = events.get(s, 0) + 1
        e1 = e + timedelta(minutes=1)
        events[e1] = events.get(e1, 0) - 1
    
    if events:
        times = sorted(events.keys())
        # build list of (time, delta)
        bad_intervals = []  # list of (start, end_exclusive) where count >= quorum
        cur_count = 0
        cur_start = None
        prev_time = None
        for t in times:
            if prev_time is not None and cur_count >= quorum:
                # bad from prev_time to t (exclusive)
                bad_intervals.append((prev_time, t))
            cur_count += events[t]
            prev_time = t
        # after last event count should be 0, no need to add more
    else:
        bad_intervals = []
    
    # merge bad_intervals into stretches (they should already be sorted and non-overlapping since sweep line)
    # bad_intervals are consecutive minute ranges where count>=quorum, in chronological order, non-overlapping
    
    # form stretches - bad_intervals themselves are maximal stretches of consecutive bad minutes since sweep line changes
    # but need to check no gap between same count>=quorum segments with count dropping below and back up instantly 
    # (impossible since each interval is maximal between events)
    
    stretches = bad_intervals  # list of (start_inclusive, end_exclusive)
    
    # Now join stretches with gap <= join_gap minutes into incidents
    incidents = []  # list of (start_inclusive, end_inclusive) in datetime minute terms
    
    if stretches:
        cur_s, cur_e = stretches[0]  # cur_e is exclusive
        for i in range(1, len(stretches)):
            s, e = stretches[i]
            gap_minutes = (s - cur_e).total_seconds() / 60
            if gap_minutes <= join_gap:
                cur_e = e
            else:
                incidents.append((cur_s, cur_e))
                cur_s, cur_e = s, e
        incidents.append((cur_s, cur_e))
    
    # filter by min_length
    final_incidents = []
    for s, e in incidents:
        length = (e - s).total_seconds() / 60
        if length >= min_length:
            final_incidents.append((s, e))  # e exclusive
    
    # Now maintenance windows - valid ones
    valid_windows = []
    for w in maintenance:
        s = parse(w["start"])
        e = parse(w["end"])
        ann = parse(w["announced"])
        required = s - timedelta(hours=notice)
        if ann <= required:
            valid_windows.append((s, e))
    
    # For each month, compute excused minutes (up to allowance), down time, incidents count
    results = []
    total_service = 0
    total_down = 0
    
    for (y, m) in month_starts:
        mstart = month_start_dt(y, m)
        mend = month_end_dt(y, m)
        month_minutes = int((mend - mstart).total_seconds() / 60)
        
        # excused minutes: gather all minutes covered by valid windows intersected with month, dedupe overlaps
        # collect intervals clipped to month
        clipped = []
        for s, e in valid_windows:
            cs = max(s, mstart)
            ce = min(e, mend)
            if cs < ce:
                clipped.append((cs, ce))
        
        # merge overlapping intervals, then take earliest allowance minutes
        clipped.sort()
        merged = []
        for cs, ce in clipped:
            if merged and cs <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], ce))
            else:
                merged.append((cs, ce))
        
        excused_minutes = 0
        remaining_allowance = allowance
        for cs, ce in merged:
            length = int((ce - cs).total_seconds() / 60)
            take = min(length, remaining_allowance)
            excused_minutes += take
            remaining_allowance -= take
            if remaining_allowance <= 0:
                break
        
        service_time = month_minutes - excused_minutes
        
        # down time: incidents intersected with month, but only the part that's "service time" 
        # down time is the part of service time that lies in incidents
        # excused minutes are NOT part of service time, so down time = (incident minutes in month) - (incident minutes that are also excused)
        
        # compute incident minutes within month
        down_minutes = 0
        incidents_count = 0
        
        for s, e in final_incidents:  # e exclusive
            # count for "first minute lies in month"
            if mstart <= s < mend:
                incidents_count += 1
            
            cs = max(s, mstart)
            ce = min(e, mend)
            if cs < ce:
                # this incident range within month: need to subtract excused minutes that overlap
                incident_len = int((ce - cs).total_seconds() / 60)
                # compute overlap with excused (merged, but only the "taken" part up to allowance)
                # need excused intervals that were actually excused (the taken portion)
                excused_overlap = 0
                remaining_for_excused_calc = allowance
                for ms, me in merged:
                    mlen = int((me - ms).total_seconds() / 60)
                    take = min(mlen, remaining_for_excused_calc)
                    if take > 0:
                        excused_end = ms + timedelta(minutes=take)
                        # overlap between [cs,ce) and [ms, excused_end)
                        ocs = max(cs, ms)
                        oce = min(ce, excused_end)
                        if ocs < oce:
                            excused_overlap += int((oce - ocs).total_seconds() / 60)
                    remaining_for_excused_calc -= take
                    if remaining_for_excused_calc <= 0:
                        break
                down_minutes += (incident_len - excused_overlap)
        
        availability = None
        if service_time > 0:
            avail_val = (service_time - down_minutes) * 100000 // service_time
            availability = avail_val
        
        total_service += service_time
        total_down += down_minutes
        
        results.append({
            "month": f"{y:04d}-{m:02d}",
            "incidents": incidents_count,
            "excused": excused_minutes,
            "down": down_minutes,
            "availability": availability
        })
    
    overall = None
    if total_service > 0:
        overall = (total_service - total_down) * 100000 // total_service
    
    return {"months": results, "overall": overall}
