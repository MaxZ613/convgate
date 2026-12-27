from datetime import datetime, timedelta

def solve(data):
    fmt = "%Y-%m-%d %H:%M"
    
    def parse(s):
        return datetime.strptime(s, fmt)
    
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
    
    def next_month(y, m):
        m += 1
        if m == 13:
            m = 1
            y += 1
        return y, m
    
    # Build events for bad minutes coverage count
    # Using sweep: +1 at start, -1 at end+1
    events = {}
    for r in reports:
        s = parse(r["start"])
        e = parse(r["end"])
        events[s] = events.get(s, 0) + 1
        e1 = e + timedelta(minutes=1)
        events[e1] = events.get(e1, 0) - 1
    
    if events:
        times = sorted(events.keys())
        # sweep to find stretches where count >= quorum
        stretches = []
        cur_count = 0
        stretch_start = None
        for i, t in enumerate(times):
            cur_count += events[t]
            if cur_count >= quorum and stretch_start is None:
                stretch_start = t
            elif cur_count < quorum and stretch_start is not None:
                # stretch ends at t - 1 minute
                stretch_end = t - timedelta(minutes=1)
                stretches.append((stretch_start, stretch_end))
                stretch_start = None
        # stretch_start shouldn't remain since events return to 0 eventually
        
        # join stretches into incidents
        incidents = []
        if stretches:
            cur_s, cur_e = stretches[0]
            for s, e in stretches[1:]:
                gap = (s - cur_e).total_seconds() / 60 - 1
                if gap <= join_gap:
                    cur_e = e
                else:
                    incidents.append((cur_s, cur_e))
                    cur_s, cur_e = s, e
            incidents.append((cur_s, cur_e))
        
        # discard short incidents
        final_incidents = []
        for s, e in incidents:
            length = (e - s).total_seconds() / 60 + 1
            if length >= min_length:
                final_incidents.append((s, e))
    else:
        final_incidents = []
    
    # Valid maintenance windows
    valid_windows = []
    for w in maintenance:
        s = parse(w["start"])
        e = parse(w["end"])
        ann = parse(w["announced"])
        required_notice = s - timedelta(hours=notice)
        if ann <= required_notice:
            valid_windows.append((s, e))
    
    # For each month, compute excused minutes and down minutes
    results = []
    total_service = 0
    total_down = 0
    
    for (y, m) in month_starts:
        m_start = month_start_dt(y, m)
        ny, nm = next_month(y, m)
        m_end = month_start_dt(ny, nm)  # exclusive end
        month_minutes = int((m_end - m_start).total_seconds() / 60)
        
        # Gather maintenance minutes within this month, sorted by time, dedup
        maint_minutes_set = set()
        for (s, e) in valid_windows:
            # window covers [s, e)
            ws = max(s, m_start)
            we = min(e, m_end)
            if ws < we:
                # add minutes from ws to we-1
                cur = ws
                while cur < we:
                    maint_minutes_set.add(cur)
                    cur += timedelta(minutes=1)
        
        maint_minutes_sorted = sorted(maint_minutes_set)
        excused_minutes = set(maint_minutes_sorted[:allowance])
        excused_count = len(excused_minutes)
        
        # down minutes: minutes in incidents that fall in this month, minus excused
        down_minutes_set = set()
        for (s, e) in final_incidents:
            # incident covers s to e inclusive
            ws = max(s, m_start)
            we_incl = min(e, m_end - timedelta(minutes=1))
            if ws <= we_incl:
                cur = ws
                while cur <= we_incl:
                    down_minutes_set.add(cur)
                    cur += timedelta(minutes=1)
        
        down_minutes_set -= excused_minutes
        down_count = len(down_minutes_set)
        
        service_time = month_minutes - excused_count
        
        # incidents count: first minute lies in this month
        incident_count = 0
        for (s, e) in final_incidents:
            if m_start <= s < m_end:
                incident_count += 1
        
        if service_time > 0:
            avail = ((service_time - down_count) * 100000) // service_time
        else:
            avail = None
        
        total_service += service_time
        total_down += down_count
        
        results.append({
            "month": f"{y:04d}-{m:02d}",
            "incidents": incident_count,
            "excused": excused_count,
            "down": down_count,
            "availability": avail
        })
    
    if total_service > 0:
        overall = ((total_service - total_down) * 100000) // total_service
    else:
        overall = None
    
    return {"months": results, "overall": overall}
