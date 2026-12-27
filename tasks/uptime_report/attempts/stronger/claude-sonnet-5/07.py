from datetime import datetime, timedelta


def parse(t):
    return datetime.strptime(t, "%Y-%m-%d %H:%M")


def month_key(y, m):
    return f"{y:04d}-{m:02d}"


def add_month(y, m, n):
    idx = (y * 12 + (m - 1)) + n
    return idx // 12, idx % 12 + 1


def solve(data):
    first_month = data["first_month"]
    months = data["months"]
    reports = data["reports"]
    quorum = data["quorum"]
    join_gap = data["join_gap"]
    min_length = data["min_length"]
    maintenance = data["maintenance"]
    notice = data["notice"]
    allowance = data["allowance"]

    fy, fm = map(int, first_month.split("-"))

    # Determine overall time range needed
    # Build list of months
    month_list = []
    for i in range(months):
        y, m = add_month(fy, fm, i)
        month_list.append((y, m))

    # month start/end in minutes since epoch (use a reference datetime)
    epoch = datetime(2000, 1, 1)

    def dt_to_min(dt):
        return int((dt - epoch).total_seconds() // 60)

    def month_start_min(y, m):
        return dt_to_min(datetime(y, m, 1))

    def month_end_min(y, m):
        # exclusive end (start of next month)
        ny, nm = add_month(y, m, 1)
        return dt_to_min(datetime(ny, nm, 1))

    # Find bad minutes using events (sweep line) - reports could span large times but at most 60 reports
    # Build events at start and end+1 for each report
    events = []
    for r in reports:
        s = dt_to_min(parse(r["start"]))
        e = dt_to_min(parse(r["end"]))  # inclusive
        events.append((s, 1))
        events.append((e + 1, -1))

    events.sort()

    # Build list of (start, end_inclusive_minute, count) intervals via sweep
    stretches = []  # list of (start, end) inclusive, where count >= quorum
    if events:
        cur_count = 0
        i = 0
        n = len(events)
        prev_time = None
        # We need to process points where count changes
        # Group events by time
        times = []
        idx = 0
        while idx < n:
            t = events[idx][0]
            delta = 0
            while idx < n and events[idx][0] == t:
                delta += events[idx][1]
                idx += 1
            times.append((t, delta))
        
        cur_count = 0
        bad_start = None
        last_time = None
        for j, (t, delta) in enumerate(times):
            # before this time point, count was cur_count, valid until t-1
            # we need to check if cur_count >= quorum for the interval [last_time, t-1]
            if last_time is not None and cur_count >= quorum:
                stretches.append((last_time, t - 1))
            cur_count += delta
            last_time = t
        # after last event, count should be 0 (since all reports closed), no need to extend

    # Merge consecutive/adjacent stretches (they might be adjacent if events created separate entries without gap)
    # Actually since bad minutes directly following each other should already merge via sweep (no gap between same-level segments)
    # But due to how we built intervals, back-to-back intervals with same count>=quorum won't happen since delta nonzero at boundary
    # merge stretches that are directly adjacent (end+1 == next start) - shouldn't normally happen distinctly, but safe:
    merged_stretches = []
    for s, e in stretches:
        if merged_stretches and s <= merged_stretches[-1][1] + 1:
            ps, pe = merged_stretches[-1]
            merged_stretches[-1] = (ps, max(pe, e))
        else:
            merged_stretches.append((s, e))

    # Now join stretches into incidents using join_gap
    incidents = []
    for s, e in merged_stretches:
        if incidents and s - incidents[-1][1] - 1 <= join_gap:
            ps, pe = incidents[-1]
            incidents[-1] = (ps, max(pe, e))
        else:
            incidents.append((s, e))

    # Filter by min_length
    final_incidents = []
    for s, e in incidents:
        length = e - s + 1
        if length >= min_length:
            final_incidents.append((s, e))

    # Maintenance: determine valid windows
    valid_windows = []
    for w in maintenance:
        s = parse(w["start"])
        e = parse(w["end"])
        ann = parse(w["announced"])
        required = s - timedelta(hours=notice)
        if ann <= required:
            valid_windows.append((dt_to_min(s), dt_to_min(e)))  # end exclusive

    # For each month compute excused minutes (with allowance cap, earliest first)
    # and down minutes, and incidents count

    results = []
    total_service = 0
    total_down = 0

    for (y, m) in month_list:
        ms = month_start_min(y, m)
        me = month_end_min(y, m)  # exclusive
        month_minutes = me - ms

        # excused minutes: collect all minutes covered by valid windows intersected with month, dedup, sorted
        # use interval approach since windows could overlap
        intervals = []
        for (ws, we) in valid_windows:
            s = max(ws, ms)
            e = min(we, me)  # exclusive
            if s < e:
                intervals.append((s, e))
        intervals.sort()
        # merge
        merged = []
        for s, e in intervals:
            if merged and s <= merged[-1][1]:
                ps, pe = merged[-1]
                merged[-1] = (ps, max(pe, e))
            else:
                merged.append((s, e))
        # total covered minutes, and apply allowance cap by taking earliest allowance minutes
        excused = 0
        remaining = allowance
        for s, e in merged:
            length = e - s
            if remaining <= 0:
                break
            take = min(length, remaining)
            excused += take
            remaining -= take

        service_time = month_minutes - excused

        # down time: intersection of final_incidents with month, counting only within service time?
        # "down time is the part of the service time that lies in incidents"
        # service time = month minutes minus excused minutes (specific minutes excused)
        # So down time = minutes that are in incidents AND in month AND NOT excused

        # build excused minute set as intervals (merged, capped version) - need actual excused intervals, not just total count
        # need to reconstruct which specific minutes are excused (earliest up to allowance)
        excused_intervals = []
        remaining = allowance
        for s, e in merged:
            if remaining <= 0:
                break
            length = e - s
            take = min(length, remaining)
            if take > 0:
                excused_intervals.append((s, s + take))
            remaining -= take

        # Now compute down time: for each incident intersect with month, subtract excused intervals
        down = 0
        incident_count = 0
        for (is_, ie) in final_incidents:
            # incident is inclusive [is_, ie], convert to exclusive end ie+1
            inc_s = is_
            inc_e = ie + 1
            s = max(inc_s, ms)
            e = min(inc_e, me)
            if s >= e:
                continue
            # count incident if first minute in month
            if ms <= is_ < me:
                incident_count += 1
            # subtract excused intervals from [s, e)
            # compute covered by excused
            covered = 0
            for (xs, xe) in excused_intervals:
                os_ = max(s, xs)
                oe = min(e, xe)
                if os_ < oe:
                    covered += oe - os_
            down += (e - s) - covered

        avail = None
        if service_time > 0:
            avail = (service_time - down) * 100000 // service_time

        results.append({
            "month": month_key(y, m),
            "incidents": incident_count,
            "excused": excused,
            "down": down,
            "availability": avail
        })

        total_service += service_time
        total_down += down

    overall = None
    if total_service > 0:
        overall = (total_service - total_down) * 100000 // total_service

    return {"months": results, "overall": overall}
