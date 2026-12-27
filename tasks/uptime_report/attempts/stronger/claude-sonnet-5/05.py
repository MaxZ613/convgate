from datetime import datetime, timedelta

def solve(data):
    def parse(t):
        dt = datetime.strptime(t, "%Y-%m-%d %H:%M")
        return dt

    def to_minute(dt, epoch):
        return int((dt - epoch).total_seconds() // 60)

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
    epoch = datetime(2000, 1, 1)

    # compute month boundaries (in minutes since epoch)
    month_bounds = []
    y, m = fy, fm
    for i in range(months_n):
        start_dt = datetime(y, m, 1)
        if m == 12:
            ny, nm = y+1, 1
        else:
            ny, nm = y, m+1
        end_dt = datetime(ny, nm, 1)
        start_min = to_minute(start_dt, epoch)
        end_min = to_minute(end_dt, epoch)  # exclusive
        month_bounds.append((f"{y:04d}-{m:02d}", start_min, end_min))
        y, m = ny, nm

    # Build coverage events for bad minutes
    # Use sweep line: +1 at start, -1 at end+1
    events = {}
    for r in reports:
        s = to_minute(parse(r["start"]), epoch)
        e = to_minute(parse(r["end"]), epoch)
        events[s] = events.get(s, 0) + 1
        events[e+1] = events.get(e+1, 0) - 1

    if events:
        pts = sorted(events.keys())
        bad_stretches = []
        cur_count = 0
        stretch_start = None
        prev_pt = None
        # sweep
        i = 0
        n = len(pts)
        cur_count = 0
        in_bad = False
        bad_start = None
        for idx in range(n):
            pt = pts[idx]
            cur_count += events[pt]
            # count applies from pt onward until next pt
            is_bad_now = cur_count >= quorum
            if is_bad_now and not in_bad:
                bad_start = pt
                in_bad = True
            elif not is_bad_now and in_bad:
                bad_stretches.append((bad_start, pt - 1))
                in_bad = False
        # if still in_bad at the end (shouldn't happen since events sum to 0 eventually)
        if in_bad:
            # shouldn't occur since all reports have finite end
            pass
    else:
        bad_stretches = []

    # Join stretches into incidents based on join_gap
    incidents = []
    for s, e in bad_stretches:
        if incidents and s - incidents[-1][1] - 1 <= join_gap:
            incidents[-1] = (incidents[-1][0], e)
        else:
            incidents.append((s, e))

    # Discard incidents shorter than min_length
    final_incidents = []
    for s, e in incidents:
        length = e - s + 1
        if length >= min_length:
            final_incidents.append((s, e))

    # Build down-minute intervals (same as final_incidents, since down covers from first to last minute of incident)
    down_intervals = final_incidents

    # Process maintenance: filter valid windows
    valid_windows = []
    for w in maintenance:
        s = to_minute(parse(w["start"]), epoch)
        e = to_minute(parse(w["end"]), epoch)  # exclusive
        ann = to_minute(parse(w["announced"]), epoch)
        # notice in hours -> minutes
        required_ann = s - notice * 60
        if ann <= required_ann:
            valid_windows.append((s, e))

    # Build set-like structure: for each month, find maintenance minutes within that month's range,
    # sorted by time (earliest first), take up to 'allowance' of them as excused.
    # Need to merge overlapping windows per month to get actual minutes (since windows may overlap)
    # but we need "earliest allowance minutes" - need actual minute-level ordering.
    # We'll generate intervals per month by intersecting valid windows with month range,
    # then merge overlapping intervals, then take minutes in order until allowance reached.

    def merge_intervals(intervals):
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
        return merged

    # Function to count down minutes within [start, end) exclusive end, given down_intervals (inclusive)
    def down_minutes_in_range(rng_start, rng_end_excl, intervals):
        total = 0
        for s, e in intervals:
            lo = max(s, rng_start)
            hi = min(e, rng_end_excl - 1)
            if lo <= hi:
                total += hi - lo + 1
        return total

    months_out = []
    total_service = 0
    total_down = 0

    for month_name, m_start, m_end in month_bounds:
        # maintenance minutes in this month, intersect with valid windows
        intervals_in_month = []
        for s, e in valid_windows:
            lo = max(s, m_start)
            hi = min(e - 1, m_end - 1)  # e is exclusive end, so inclusive end is e-1
            if lo <= hi:
                intervals_in_month.append((lo, hi))
        merged = merge_intervals(intervals_in_month)

        # take earliest 'allowance' minutes from merged intervals (sorted by start, since merged are sorted and non-overlapping)
        excused_count = 0
        remaining = allowance
        excused_intervals = []
        for s, e in merged:
            if remaining <= 0:
                break
            length = e - s + 1
            take = min(length, remaining)
            if take > 0:
                excused_intervals.append((s, s + take - 1))
                excused_count += take
                remaining -= take

        # incidents starting in this month
        inc_count = 0
        for s, e in final_incidents:
            if m_start <= s < m_end:
                inc_count += 1

        # down time: down minutes in month's service time (i.e., down minutes in month minus those excused)
        # down time = minutes in month that are in incidents AND in service time (i.e., not excused)
        # service time = month minutes - excused minutes
        # down = down minutes in month that are not excused

        down_in_month = down_minutes_in_range(m_start, m_end, down_intervals)

        # down minutes that are also excused (overlap between down_intervals and excused_intervals)
        down_and_excused = 0
        for ds, de in down_intervals:
            for es, ee in excused_intervals:
                lo = max(ds, es)
                hi = min(de, ee)
                if lo <= hi:
                    down_and_excused += hi - lo + 1

        down_time = down_in_month - down_and_excused

        month_total_minutes = m_end - m_start
        service_time = month_total_minutes - excused_count

        if service_time > 0:
            avail = ((service_time - down_time) * 100000) // service_time
        else:
            avail = None

        months_out.append({
            "month": month_name,
            "incidents": inc_count,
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

    return {"months": months_out, "overall": overall}
