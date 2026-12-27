def solve(data):
    from datetime import datetime, timezone, timedelta
    
    def parse_time(s):
        # Returns minutes since some epoch. Use datetime.
        dt = datetime.strptime(s, "%Y-%m-%d %H:%M")
        # Minutes since 2000-01-01 00:00
        epoch = datetime(2000, 1, 1, 0, 0)
        return int((dt - epoch).total_seconds() // 60)
    
    def month_range(year, month, count):
        # Returns list of (start_min, end_min_exclusive) for each month
        epoch = datetime(2000, 1, 1, 0, 0)
        result = []
        y, m = year, month
        for _ in range(count):
            start_dt = datetime(y, m, 1, 0, 0)
            if m == 12:
                end_dt = datetime(y + 1, 1, 1, 0, 0)
            else:
                end_dt = datetime(y, m + 1, 1, 0, 0)
            start_min = int((start_dt - epoch).total_seconds() // 60)
            end_min = int((end_dt - epoch).total_seconds() // 60)
            result.append((f"{y:04d}-{m:02d}", start_min, end_min))
            m += 1
            if m > 12:
                m = 1
                y += 1
        return result
    
    first_month = data["first_month"]
    num_months = data["months"]
    reports = data["reports"]
    quorum = data["quorum"]
    join_gap = data["join_gap"]
    min_length = data["min_length"]
    maintenance = data["maintenance"]
    notice = data["notice"]
    allowance = data["allowance"]
    
    fy, fm = int(first_month[:4]), int(first_month[5:7])
    months_info = month_range(fy, fm, num_months)
    
    # Overall time range we care about for incidents: all time
    # But reports can be anywhere; we need to find all bad minutes globally
    # then form incidents, then intersect with our months
    
    # Step 1: Find bad minutes using interval counting
    # For each probe, union its intervals, then count coverage >= quorum
    
    # Collect per-probe intervals
    from collections import defaultdict
    probe_intervals = defaultdict(list)
    for r in reports:
        probe = r["probe"]
        s = parse_time(r["start"])
        e = parse_time(r["end"])
        probe_intervals[probe].append((s, e))  # inclusive both ends
    
    # For each probe, merge intervals and create sorted list
    def merge_intervals_inclusive(intervals):
        if not intervals:
            return []
        intervals.sort()
        merged = [list(intervals[0])]
        for s, e in intervals[1:]:
            if s <= merged[-1][1] + 1:
                merged[-1][1] = max(merged[-1][1], e)
            else:
                merged.append([s, e])
        return merged
    
    # Use sweep line to find minutes covered by >= quorum probes
    # Events: +1 at start, -1 at end+1
    events = []
    for probe, intervals in probe_intervals.items():
        merged = merge_intervals_inclusive(intervals)
        for s, e in merged:
            events.append((s, 1))
            events.append((e + 1, -1))
    
    if not events:
        # No reports, no incidents
        incidents = []
    else:
        events.sort()
        # Find stretches where count >= quorum
        stretches = []  # list of (start, end) inclusive
        current_count = 0
        prev_time = None
        stretch_start = None
        
        # Process events
        i = 0
        all_times = sorted(set(t for t, _ in events))
        
        # Better: process event by event
        events_sorted = sorted(events, key=lambda x: x[0])
        
        # Group events by time
        from itertools import groupby
        time_events = []
        for t, grp in groupby(events_sorted, key=lambda x: x[0]):
            delta = sum(v for _, v in grp)
            time_events.append((t, delta))
        
        current_count = 0
        stretch_start = None
        prev_t = None
        stretches = []
        
        for idx, (t, delta) in enumerate(time_events):
            # Before this time, count was current_count
            # If current_count >= quorum, minutes [prev_t, t-1] are bad
            if current_count >= quorum and prev_t is not None:
                # bad minutes from prev_t to t-1
                seg_start = prev_t
                seg_end = t - 1
                if stretch_start is None:
                    stretch_start = seg_start
                stretch_end = seg_end
                # We'll finalize stretches later; just track continuous bad regions
                # Actually let's collect segments and merge
                stretches.append((seg_start, seg_end))
            current_count += delta
            prev_t = t
        
        # After last event, current_count should be 0
        # Merge adjacent/overlapping stretch segments into actual stretches
        def merge_stretches(segs):
            if not segs:
                return []
            segs.sort()
            merged = [list(segs[0])]
            for s, e in segs[1:]:
                if s <= merged[-1][1] + 1:
                    merged[-1][1] = max(merged[-1][1], e)
                else:
                    merged.append([s, e])
            return [tuple(x) for x in merged]
        
        stretches = merge_stretches(stretches)
        
        # Now join stretches with join_gap into incidents
        incidents = []
        if stretches:
            cur_start, cur_end = stretches[0]
            for s, e in stretches[1:]:
                gap = s - cur_end - 1
                if gap <= join_gap:
                    cur_end = e
                else:
                    incidents.append((cur_start, cur_end))
                    cur_start, cur_end = s, e
            incidents.append((cur_start, cur_end))
        
        # Filter by min_length
        incidents = [(s, e) for s, e in incidents if (e - s + 1) >= min_length]
    
    # Step 2: Process maintenance windows
    # Valid if announced >= notice hours before start
    notice_minutes = notice * 60
    valid_windows = []
    for w in maintenance:
        s = parse_time(w["start"])
        e = parse_time(w["end"])  # exclusive
        ann = parse_time(w["announced"])
        if s - ann >= notice_minutes:
            valid_windows.append((s, e))  # [s, e) in minutes
    
    # For each month, find excused minutes (up to allowance)
    # Excused minutes = minutes in valid windows intersected with month,
    # earliest `allowance` of them
    
    # For each month, compute:
    # - total minutes in month
    # - excused minutes (from valid windows, capped at allowance, earliest first)
    # - down minutes (incidents intersected with month, minus excused minutes)
    # - incidents count (incidents whose first minute is in this month)
    
    month_results = []
    total_service = 0
    total_down = 0
    
    for month_label, m_start, m_end in months_info:
        month_total = m_end - m_start  # total minutes in month
        
        # Find valid window minutes in this month
        # Collect all window intervals intersected with [m_start, m_end)
        window_minutes_in_month = []
        for ws, we in valid_windows:
            # intersect [ws, we) with [m_start, m_end)
            cs = max(ws, m_start)
            ce = min(we, m_end)
            if cs < ce:
                window_minutes_in_month.append((cs, ce))
        
        # Merge these intervals (they're half-open [s,e))
        def merge_half_open(intervals):
            if not intervals:
                return []
            intervals.sort()
            merged = [list(intervals[0])]
            for s, e in intervals[1:]:
                if s <= merged[-1][1]:
                    merged[-1][1] = max(merged[-1][1], e)
                else:
                    merged.append([s, e])
            return [tuple(x) for x in merged]
        
        window_minutes_in_month = merge_half_open(window_minutes_in_month)
        
        # Total window minutes in month
        total_window = sum(e - s for s, e in window_minutes_in_month)
        
        # Excused = min(total_window, allowance), but we take earliest allowance minutes
        # Since intervals are sorted, take from the front
        excused_intervals = []
        remaining = allowance
        for ws, we in window_minutes_in_month:
            if remaining <= 0:
                break
            length = we - ws
            take = min(length, remaining)
            excused_intervals.append((ws, ws + take))
            remaining -= take
        
        excused_minutes = sum(e - s for s, e in excused_intervals)
        
        # Service time = month_total - excused_minutes
        service_time = month_total - excused_minutes
        
        # Find incidents whose first minute is in this month
        # and compute down time (incident minutes in month, minus excused)
        
        month_incident_count = 0
        down_minutes = 0
        
        # For down time: incident minutes in [m_start, m_end), minus excused minutes in those
        # Incident minutes in month: intersect each incident with [m_start, m_end)
        incident_in_month = []
        for inc_s, inc_e in incidents:
            # incident covers [inc_s, inc_e] inclusive = [inc_s, inc_e+1) half-open
            cs = max(inc_s, m_start)
            ce = min(inc_e + 1, m_end)
            if cs < ce:
                incident_in_month.append((cs, ce))
            # Count incidents whose first minute is in this month
            if m_start <= inc_s < m_end:
                month_incident_count += 1
        
        # Merge incident intervals in month
        incident_in_month = merge_half_open(incident_in_month)
        
        # Down time = incident minutes in month minus excused minutes that overlap with incident minutes
        # i.e., subtract excused_intervals from incident_in_month
        def subtract_intervals(base, subtract):
            # Both are sorted, non-overlapping, half-open
            result = []
            si = 0
            for bs, be in base:
                curr_s = bs
                while si < len(subtract) and subtract[si][1] <= curr_s:
                    si += 1
                j = si
                curr = curr_s
                while j < len(subtract) and subtract[j][0] < be:
                    ss, se = subtract[j]
                    if ss > curr:
                        result.append((curr, min(ss, be)))
                    curr = max(curr, se)
                    j += 1
                if curr < be:
                    result.append((curr, be))
            return result
        
        down_intervals = subtract_intervals(incident_in_month, excused_intervals)
        down_minutes = sum(e - s for s, e in down_intervals)
        
        # Availability
        if service_time == 0:
            avail = None
        else:
            avail = (service_time - down_minutes) * 100000 // service_time
        
        month_results.append({
            "month": month_label,
            "incidents": month_incident_count,
            "excused": excused_minutes,
            "down": down_minutes,
            "availability": avail
        })
        
        total_service += service_time
        total_down += down_minutes
    
    if total_service == 0:
        overall = None
    else:
        overall = (total_service - total_down) * 100000 // total_service
    
    return {
        "months": month_results,
        "overall": overall
    }
