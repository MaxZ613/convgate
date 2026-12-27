from datetime import datetime, timedelta

def solve(data):
    def parse(t):
        dt = datetime.strptime(t, "%Y-%m-%d %H:%M")
        epoch = datetime(2000, 1, 1)
        return int((dt - epoch).total_seconds() // 60)

    def month_start(year, month):
        return parse(f"{year:04d}-{month:02d}-01 00:00")

    first_month = data["first_month"]
    months_n = data["months"]
    fy, fm = map(int, first_month.split("-"))

    # build list of (year, month) for each month in report
    month_list = []
    y, m = fy, fm
    for _ in range(months_n):
        month_list.append((y, m))
        m += 1
        if m == 13:
            m = 1
            y += 1

    def days_in_month(year, month):
        if month == 12:
            ny, nm = year + 1, 1
        else:
            ny, nm = year, month + 1
        start = month_start(year, month)
        end = month_start(ny, nm)
        return end - start

    # Step 1: find bad minutes via sweep line over reports
    reports = data["reports"]
    quorum = data["quorum"]
    join_gap = data["join_gap"]
    min_length = data["min_length"]

    events = []  # (minute, delta) at start add 1, at end+1 subtract 1
    for r in reports:
        s = parse(r["start"])
        e = parse(r["end"])
        events.append((s, 1))
        events.append((e + 1, -1))

    if events:
        events.sort()
        # sweep to find bad minute stretches
        bad_stretches = []  # list of (start, end) inclusive
        cur_count = 0
        i = 0
        n = len(events)
        # collect all event points, process intervals between consecutive distinct points
        # We need to know count at each minute range
        points = sorted(set(p for p, d in events))
        # build delta at each point
        delta_map = {}
        for p, d in events:
            delta_map[p] = delta_map.get(p, 0) + d
        
        cur_count = 0
        stretch_start = None
        prev_point = None
        bad_stretches = []
        
        sorted_points = sorted(delta_map.keys())
        for idx, p in enumerate(sorted_points):
            # before applying delta at p, the count was cur_count from prev_point to p-1
            if prev_point is not None and cur_count >= quorum:
                # minutes [prev_point, p-1] are bad
                bad_stretches.append((prev_point, p - 1))
            cur_count += delta_map[p]
            prev_point = p
        # after last point, count should be 0 (all ends processed), no need to extend further
        
        # Now merge directly adjacent bad_stretches (shouldn't need since prev_point segments are maximal by construction, but could be adjacent)
        # merge stretches that touch (end+1 == next start) since they come from different point ranges but same count>=quorum
        merged_stretches = []
        for s, e in bad_stretches:
            if merged_stretches and s == merged_stretches[-1][1] + 1:
                ms, me = merged_stretches[-1]
                merged_stretches[-1] = (ms, e)
            else:
                merged_stretches.append((s, e))
        bad_stretches = merged_stretches
    else:
        bad_stretches = []

    # Step 2: join stretches into incidents based on join_gap
    incidents = []
    for s, e in bad_stretches:
        if incidents and s - incidents[-1][1] - 1 <= join_gap:
            incidents[-1] = (incidents[-1][0], e)
        else:
            incidents.append((s, e))

    # Step 3: discard incidents shorter than min_length
    final_incidents = []
    for s, e in incidents:
        length = e - s + 1
        if length >= min_length:
            final_incidents.append((s, e))

    # Step 4: maintenance windows - determine validity
    notice = data["notice"]
    allowance = data["allowance"]
    maintenance = data["maintenance"]

    valid_windows = []  # (start, end_exclusive) in minute indices
    for w in maintenance:
        s = parse(w["start"])
        e = parse(w["end"])
        ann = parse(w["announced"])
        # notice hours before start
        required = s - notice * 60
        if ann <= required:
            valid_windows.append((s, e))

    # Step 5: for each month, compute excused minutes (earliest allowance minutes from valid windows, maintenance minutes covering that month)
    # Build an interval list of all maintenance minutes (as individual minutes is too much; use interval merge per month)
    
    # merge valid windows into non-overlapping intervals first (union), sorted
    if valid_windows:
        vw = sorted(valid_windows)
        merged_vw = []
        for s, e in vw:
            if merged_vw and s <= merged_vw[-1][1]:
                ms, me = merged_vw[-1]
                merged_vw[-1] = (ms, max(me, e))
            else:
                merged_vw.append((s, e))
    else:
        merged_vw = []

    # Build incidents as a sorted list for down-time computation
    # incidents are already in minute index ranges, inclusive both ends
    
    def overlap_len(s1, e1, s2, e2):
        # inclusive-inclusive overlap length
        lo = max(s1, s2)
        hi = min(e1, e2)
        if hi < lo:
            return 0
        return hi - lo + 1

    months_out = []
    total_service = 0
    total_down = 0

    for (year, mo) in month_list:
        m_start = month_start(year, mo)
        m_end = m_start + days_in_month(year, mo) - 1  # inclusive last minute
        total_minutes = m_end - m_start + 1

        # excused: find all maintenance minutes within this month, in time order, take first `allowance`
        # collect intervals intersected with month range
        excused_count = 0
        remaining_allowance = allowance
        for (ws, we) in merged_vw:
            # we is exclusive end of window; convert to inclusive end = we - 1
            we_incl = we - 1
            if we_incl < ws:
                continue  # zero length window, shouldn't happen per constraints but just in case
            # intersect with month
            lo = max(ws, m_start)
            hi = min(we_incl, m_end)
            if hi < lo:
                continue
            length = hi - lo + 1
            if remaining_allowance <= 0:
                break
            take = min(length, remaining_allowance)
            excused_count += take
            remaining_allowance -= take
            if remaining_allowance <= 0:
                break
        # Note: merged_vw sorted by start time ensures "earliest" order

        service_time = total_minutes - excused_count

        # down time: part of service time that lies in incidents
        # down time = minutes in month that are in some incident AND in service time (i.e., not excused)
        # We need exact minutes excused - but we only tracked counts, not exact positions!
        # Need to track actual excused minute ranges for overlap with incidents.
        
        months_out.append({
            "year": year, "mo": mo, "m_start": m_start, "m_end": m_end,
            "total_minutes": total_minutes, "excused_count": excused_count
        })

    # Redo properly: we need exact excused minute positions per month to subtract from down time correctly
    # Rebuild with explicit interval tracking of excused minutes (as list of intervals) per month
    
    final_months_out = []
    for (year, mo) in month_list:
        m_start = month_start(year, mo)
        m_end = m_start + days_in_month(year, mo) - 1
        total_minutes = m_end - m_start + 1

        remaining_allowance = allowance
        excused_intervals = []
        for (ws, we) in merged_vw:
            we_incl = we - 1
            if we_incl < ws:
                continue
            lo = max(ws, m_start)
            hi = min(we_incl, m_end)
            if hi < lo:
                continue
            if remaining_allowance <= 0:
                break
            length = hi - lo + 1
            take = min(length, remaining_allowance)
            # take the earliest `take` minutes from [lo, hi]
            excused_intervals.append((lo, lo + take - 1))
            remaining_allowance -= take
            if remaining_allowance <= 0:
                break

        excused_count = sum(e - s + 1 for s, e in excused_intervals)
        service_time = total_minutes - excused_count

        # compute down time: minutes in month, in incidents, not in excused_intervals
        down_time = 0
        incident_count_this_month = 0
        for (is_, ie) in final_incidents:
            # count incident if first minute in month
            if m_start <= is_ <= m_end:
                incident_count_this_month += 1
            # overlap with month
            lo = max(is_, m_start)
            hi = min(ie, m_end)
            if hi < lo:
                continue
            # subtract excused parts within [lo, hi]
            # compute total overlap length then subtract overlap with excused intervals
            total_overlap = hi - lo + 1
            excused_overlap = 0
            for (es, ee) in excused_intervals:
                o = overlap_len(lo, hi, es, ee)
                excused_overlap += o
            down_time += total_overlap - excused_overlap

        if service_time > 0:
            avail = ((service_time - down_time) * 100000) // service_time
        else:
            avail = None

        final_months_out.append({
            "month": f"{year:04d}-{mo:02d}",
            "incidents": incident_count_this_month,
            "excused": excused_count,
            "down": down_time,
            "availability": avail
        })

        total_service += service_time
        total_down += down_time

    if total_service > 0:
        overall = ((total_service - total_down) * 100000) // total_service
    else:
        overall = None

    return {"months": final_months_out, "overall": overall}
