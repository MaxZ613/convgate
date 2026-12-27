from datetime import datetime, timedelta

def parse_time(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M")

def solve(data):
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

    def month_start(y, m):
        return datetime(y, m, 1)

    def add_month(y, m, n):
        total = (y * 12 + (m - 1)) + n
        return total // 12, total % 12 + 1

    # Determine overall month boundaries
    month_bounds = []
    for i in range(months_n):
        y, m = add_month(fy, fm, i)
        start = month_start(y, m)
        ny, nm = add_month(y, m, 1)
        end = month_start(ny, nm)  # exclusive
        month_bounds.append((f"{y:04d}-{m:02d}", start, end))

    overall_start = month_bounds[0][1]
    overall_end = month_bounds[-1][2]

    # Build minute-level events using sweep: count overlapping intervals per minute
    # Use coordinate compression with events at minute granularity
    if reports:
        events = {}
        for r in reports:
            s = parse_time(r["start"])
            e = parse_time(r["end"])  # inclusive end minute
            # covers minutes s..e inclusive -> as [s, e+1) in minute terms
            e_excl = e + timedelta(minutes=1)
            events[s] = events.get(s, 0) + 1
            events[e_excl] = events.get(e_excl, 0) - 1
        
        times = sorted(events.keys())
        # Build list of (time, delta) and sweep to find bad intervals
        bad_intervals = []  # list of [start, end_excl) where count >= quorum
        count = 0
        cur_start = None
        for i, t in enumerate(times):
            count += events[t]
            if count >= quorum and cur_start is None:
                cur_start = t
            elif count < quorum and cur_start is not None:
                bad_intervals.append((cur_start, t))
                cur_start = None
        # cur_start should be None at end since count returns to 0 eventually
        
        # Convert bad_intervals (each in minutes, [start,end) ) into stretches of consecutive bad minutes
        # bad_intervals are already maximal intervals where count>=quorum continuously
        # Now join intervals with gap <= join_gap minutes between them
        incidents = []
        if bad_intervals:
            cur_s, cur_e = bad_intervals[0]  # cur_e is exclusive end
            for s, e in bad_intervals[1:]:
                gap = (s - cur_e).total_seconds() / 60  # minutes between end of prev and start of next
                if gap <= join_gap:
                    cur_e = e
                else:
                    incidents.append((cur_s, cur_e))
                    cur_s, cur_e = s, e
            incidents.append((cur_s, cur_e))
        
        # Filter by min_length (length in minutes = (end-start) since end exclusive, start to last bad minute inclusive)
        final_incidents = []
        for s, e in incidents:
            length = (e - s).total_seconds() / 60
            if length >= min_length:
                final_incidents.append((s, e))
    else:
        final_incidents = []

    # Now compute down minutes per month and incidents count per month
    incidents_per_month = [0] * months_n
    down_per_month = [0] * months_n

    for (s, e) in final_incidents:
        # find which month contains s (first minute) for incident count
        for i, (_, mstart, mend) in enumerate(month_bounds):
            if mstart <= s < mend:
                incidents_per_month[i] += 1
                break
        # compute overlap with each month for down time
        for i, (_, mstart, mend) in enumerate(month_bounds):
            ov_s = max(s, mstart)
            ov_e = min(e, mend)
            if ov_s < ov_e:
                down_per_month[i] += int((ov_e - ov_s).total_seconds() / 60)

    # Maintenance: determine valid windows
    valid_windows = []
    for w in maintenance:
        s = parse_time(w["start"])
        e = parse_time(w["end"])
        ann = parse_time(w["announced"])
        required_notice = s - timedelta(hours=notice)
        if ann <= required_notice:
            valid_windows.append((s, e))

    # Excused minutes per month: merge valid window minutes, assign to months, cap by allowance, earliest first
    # Build minute intervals overlapping each month, then need union of covered minutes (since windows may overlap)
    # Use sweep again for valid windows to get union intervals
    excused_per_month = [0] * months_n

    if valid_windows:
        events2 = {}
        for s, e in valid_windows:
            events2[s] = events2.get(s, 0) + 1
            events2[e] = events2.get(e, 0) - 1
        times2 = sorted(events2.keys())
        count = 0
        cur_start = None
        union_intervals = []
        for t in times2:
            count += events2[t]
            if count > 0 and cur_start is None:
                cur_start = t
            elif count == 0 and cur_start is not None:
                union_intervals.append((cur_start, t))
                cur_start = None
        
        # For each month, compute total covered minutes within month, sorted by time (earliest first),
        # then apply allowance cap to get excused count.
        for i, (_, mstart, mend) in enumerate(month_bounds):
            # collect sub-intervals of union_intervals that overlap this month, in order
            total_minutes = 0
            for (s, e) in union_intervals:
                ov_s = max(s, mstart)
                ov_e = min(e, mend)
                if ov_s < ov_e:
                    length = int((ov_e - ov_s).total_seconds() / 60)
                    if total_minutes >= allowance:
                        # already at cap, none more excused from this interval
                        continue
                    remaining_allowance = allowance - total_minutes
                    excused_here = min(length, remaining_allowance)
                    excused_per_month[i] += excused_here
                    total_minutes += length  # track total seen so far (not excused) to cap properly
            # Note: union_intervals already sorted by start time since sweep processed in time order
    
    # Compute availability per month
    result_months = []
    total_service = 0
    total_down = 0
    for i in range(months_n):
        name, mstart, mend = month_bounds[i]
        total_month_minutes = int((mend - mstart).total_seconds() / 60)
        excused = excused_per_month[i]
        down = down_per_month[i]
        service_time = total_month_minutes - excused
        if service_time > 0:
            avail = ((service_time - down) * 100000) // service_time
        else:
            avail = None
        
        result_months.append({
            "month": name,
            "incidents": incidents_per_month[i],
            "excused": excused,
            "down": down,
            "availability": avail
        })
        
        total_service += service_time
        total_down += down
    
    if total_service > 0:
        overall = ((total_service - total_down) * 100000) // total_service
    else:
        overall = None
    
    return {"months": result_months, "overall": overall}
