def solve(data):
    from datetime import datetime, timedelta, timezone
    import calendar
    
    def parse_time(s):
        # Returns minutes since some epoch. Use datetime.
        dt = datetime.strptime(s, "%Y-%m-%d %H:%M")
        return int(dt.replace(tzinfo=timezone.utc).timestamp() // 60)
    
    def parse_month(s):
        return datetime.strptime(s, "%Y-%m")
    
    def month_minutes(year, month):
        # Returns list of (start_min, end_min) inclusive for the month
        days = calendar.monthrange(year, month)[1]
        dt_start = datetime(year, month, 1, tzinfo=timezone.utc)
        start_min = int(dt_start.timestamp() // 60)
        end_min = start_min + days * 1440 - 1
        return start_min, end_min
    
    first_month_dt = parse_month(data["first_month"])
    num_months = data["months"]
    quorum = data["quorum"]
    join_gap = data["join_gap"]
    min_length = data["min_length"]
    notice = data["notice"]  # hours
    allowance = data["allowance"]  # minutes per month
    
    # Build list of months
    months_list = []
    for i in range(num_months):
        m = first_month_dt.month - 1 + i
        year = first_month_dt.year + m // 12
        month = m % 12 + 1
        months_list.append((year, month))
    
    # Step 1: Find bad minutes using probe reports
    # For each minute, count how many distinct probes report it
    # But we can't enumerate all minutes - use interval approach
    
    reports = data["reports"]
    # Build events: for each probe, list of [start, end] intervals (inclusive)
    from collections import defaultdict
    probe_intervals = defaultdict(list)
    for r in reports:
        s = parse_time(r["start"])
        e = parse_time(r["end"])
        probe_intervals[r["probe"]].append((s, e))
    
    # Find bad minutes: use sweep line
    # Create events for each probe's coverage (merged per probe first to avoid double counting)
    def merge_intervals(intervals):
        if not intervals:
            return []
        intervals = sorted(intervals)
        merged = [list(intervals[0])]
        for s, e in intervals[1:]:
            if s <= merged[-1][1] + 1:
                merged[-1][1] = max(merged[-1][1], e)
            else:
                merged.append([s, e])
        return [tuple(x) for x in merged]
    
    # Sweep line to find minutes covered by >= quorum probes
    events = []
    for probe, intervals in probe_intervals.items():
        merged = merge_intervals(intervals)
        for s, e in merged:
            events.append((s, 1))
            events.append((e + 1, -1))
    
    events.sort()
    
    # Find stretches of bad minutes
    bad_stretches = []
    count = 0
    prev_time = None
    stretch_start = None
    
    # Process events to find intervals where count >= quorum
    all_times = sorted(set(t for t, _ in events))
    
    event_map = defaultdict(int)
    for t, d in events:
        event_map[t] += d
    
    all_event_times = sorted(event_map.keys())
    
    count = 0
    segments = []  # (start, end) where count >= quorum
    
    for i, t in enumerate(all_event_times):
        # Before applying event at t, we have 'count' active from prev_t to t-1
        if i > 0:
            prev_t = all_event_times[i-1]
            if count >= quorum:
                segments.append((prev_t, t - 1))
        count += event_map[t]
    # After last event, count should be 0
    
    # Now join segments that are adjacent or overlap
    bad_stretches = merge_intervals(segments) if segments else []
    
    # Join stretches with gap <= join_gap into incidents
    incidents = []
    if bad_stretches:
        cur_start, cur_end = bad_stretches[0]
        for s, e in bad_stretches[1:]:
            gap = s - cur_end - 1
            if gap <= join_gap:
                cur_end = e
            else:
                incidents.append((cur_start, cur_end))
                cur_start, cur_end = s, e
        incidents.append((cur_start, cur_end))
    
    # Discard incidents shorter than min_length
    incidents = [(s, e) for s, e in incidents if (e - s + 1) >= min_length]
    
    # Step 2: Process maintenance windows
    maintenance = data["maintenance"]
    notice_minutes = notice * 60
    
    valid_windows = []
    for w in maintenance:
        s = parse_time(w["start"])
        e = parse_time(w["end"]) - 1  # end is exclusive, so last covered minute is e-1
        announced = parse_time(w["announced"])
        # Valid if announced + notice_minutes <= s
        if announced + notice_minutes <= s:
            valid_windows.append((s, e))
    
    # For each month, find excused minutes (up to allowance)
    # Excused minutes are covered by valid windows, up to allowance earliest ones
    
    month_results = []
    total_service = 0
    total_down = 0
    total_incidents_check = None  # not needed for overall
    
    for year, month in months_list:
        m_start, m_end = month_minutes(year, month)
        month_label = f"{year:04d}-{month:02d}"
        
        # Find valid window minutes in this month, in order
        # Collect all covered minute intervals within month from valid windows
        window_intervals_in_month = []
        for ws, we in valid_windows:
            # Intersect with [m_start, m_end]
            cs = max(ws, m_start)
            ce = min(we, m_end)
            if cs <= ce:
                window_intervals_in_month.append((cs, ce))
        
        # Merge them
        window_intervals_in_month = merge_intervals(window_intervals_in_month)
        
        # Take earliest 'allowance' minutes
        excused_intervals = []
        remaining = allowance
        for s, e in window_intervals_in_month:
            if remaining <= 0:
                break
            length = e - s + 1
            if length <= remaining:
                excused_intervals.append((s, e))
                remaining -= length
            else:
                excused_intervals.append((s, s + remaining - 1))
                remaining = 0
        
        excused_count = sum(e - s + 1 for s, e in excused_intervals)
        
        # Service time = all minutes in month - excused
        month_total = m_end - m_start + 1
        service_time = month_total - excused_count
        
        # Down time = incident minutes in this month that are not excused
        # For each incident overlapping this month, find minutes in month not in excused
        down_minutes = 0
        
        # Build excused set as sorted intervals for subtraction
        def subtract_intervals(base_intervals, subtract):
            # base_intervals and subtract are sorted, non-overlapping
            result = []
            si = 0
            for bs, be in base_intervals:
                # subtract from [bs, be]
                cur = bs
                while si < len(subtract) and subtract[si][1] < cur:
                    si += 1
                j = si
                while j < len(subtract) and subtract[j][0] <= be:
                    ss, se = subtract[j]
                    if cur < ss:
                        result.append((cur, min(ss - 1, be)))
                    cur = max(cur, se + 1)
                    j += 1
                if cur <= be:
                    result.append((cur, be))
            return result
        
        incident_intervals_in_month = []
        for inc_s, inc_e in incidents:
            cs = max(inc_s, m_start)
            ce = min(inc_e, m_end)
            if cs <= ce:
                incident_intervals_in_month.append((cs, ce))
        
        # incident minutes not excused
        down_intervals = subtract_intervals(incident_intervals_in_month, excused_intervals)
        down_minutes = sum(e - s + 1 for s, e in down_intervals)
        
        # Count incidents whose first minute is in this month
        inc_count = sum(1 for inc_s, inc_e in incidents if m_start <= inc_s <= m_end)
        
        # Availability
        if service_time == 0:
            availability = None
        else:
            availability = int((service_time - down_minutes) * 100000 // service_time)
        
        total_service += service_time
        total_down += down_minutes
        
        month_results.append({
            "month": month_label,
            "incidents": inc_count,
            "excused": excused_count,
            "down": down_minutes,
            "availability": availability
        })
    
    if total_service == 0:
        overall = None
    else:
        overall = int((total_service - total_down) * 100000 // total_service)
    
    return {
        "months": month_results,
        "overall": overall
    }
