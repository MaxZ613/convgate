from datetime import datetime, timedelta

def solve(data):
    def parse(s):
        return datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]), int(s[11:13]), int(s[14:16]))

    EPOCH = datetime(2000, 1, 1)

    def to_min(dt):
        return int((dt - EPOCH).total_seconds() // 60)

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

    # month boundaries in minute indices
    month_list = []
    y, m = fy, fm
    for _ in range(months_n):
        start_dt = datetime(y, m, 1)
        if m == 12:
            ny, nm = y+1, 1
        else:
            ny, nm = y, m+1
        end_dt = datetime(ny, nm, 1)
        month_list.append((f"{y:04d}-{m:02d}", to_min(start_dt), to_min(end_dt)))
        y, m = ny, nm

    # Build bad minute coverage using sweep of intervals
    # events: +1 at start, -1 at end+1
    events = {}
    for r in reports:
        s = to_min(parse(r["start"]))
        e = to_min(parse(r["end"]))
        events[s] = events.get(s, 0) + 1
        events[e+1] = events.get(e+1, 0) - 1

    if events:
        pts = sorted(events.keys())
        bad_stretches = []
        cur_count = 0
        stretch_start = None
        prev_pt = None
        # We need to walk through points and track intervals where count >= quorum
        # Build list of (point, delta) sorted
        running = 0
        in_bad = False
        bad_start = None
        for i, p in enumerate(pts):
            running += events[p]
            # after applying event at p, the count from p onward (until next point) is `running`
            if running >= quorum:
                if not in_bad:
                    in_bad = True
                    bad_start = p
            else:
                if in_bad:
                    # bad region was from bad_start to p-1
                    bad_stretches.append((bad_start, p-1))
                    in_bad = False
        # if still in_bad at the end, that means it stayed >=quorum - shouldn't happen since it must eventually go to 0, 
        # but just in case handle it (won't occur given well-formed events summing to 0 eventually)
        if in_bad:
            bad_stretches.append((bad_start, pts[-1]))
    else:
        bad_stretches = []

    # merge stretches into incidents using join_gap
    incidents = []
    if bad_stretches:
        bad_stretches.sort()
        cur_s, cur_e = bad_stretches[0]
        for s, e in bad_stretches[1:]:
            if s - cur_e - 1 <= join_gap:
                cur_e = max(cur_e, e)
            else:
                incidents.append((cur_s, cur_e))
                cur_s, cur_e = s, e
        incidents.append((cur_s, cur_e))

    # discard short incidents
    incidents = [(s, e) for (s, e) in incidents if (e - s + 1) >= min_length]

    # Maintenance: filter valid windows
    valid_windows = []
    for w in maintenance:
        s = to_min(parse(w["start"]))
        e = to_min(parse(w["end"]))  # exclusive
        ann = to_min(parse(w["announced"]))
        # notice: announced must be >= notice hours before start
        required_ann_by = s - notice * 60
        if ann <= required_ann_by:
            valid_windows.append((s, e))

    # Build excused minutes set per month: need minutes covered by valid windows, 
    # take earliest `allowance` per month (dedup overlapping minutes)
    # Merge valid windows into minute set via sweep per month boundary needed, 
    # but windows may span months - we need minute-level membership.
    # Build sorted merged intervals of covered minutes (union, since overlapping counts once as a minute)
    if valid_windows:
        valid_windows.sort()
        merged = []
        cs, ce = valid_windows[0]
        for s, e in valid_windows[1:]:
            if s <= ce:
                ce = max(ce, e)
            else:
                merged.append((cs, ce))
                cs, ce = s, e
        merged.append((cs, ce))
    else:
        merged = []

    # For each month, gather covered minutes within month, sorted, take first `allowance` of them as excused
    months_out = []
    total_service = 0
    total_down = 0

    for name, mstart, mend in month_list:
        # excused: intersect merged windows with [mstart, mend), take earliest allowance minutes
        # collect minute ranges within month
        ranges_in_month = []
        for s, e in merged:
            # window covers [s, e) exclusive end
            is_ = max(s, mstart)
            ie_ = min(e, mend)  # exclusive
            if is_ < ie_:
                ranges_in_month.append((is_, ie_))
        # sort by start (already sorted since merged sorted and non-overlapping)
        ranges_in_month.sort()
        excused_count = 0
        remaining = allowance
        for (rs, re) in ranges_in_month:
            length = re - rs
            if remaining <= 0:
                break
            take = min(length, remaining)
            excused_count += take
            remaining -= take

        service_time = (mend - mstart) - excused_count

        # down time: part of service time that lies in incidents
        # need minutes in month that are in incidents AND not excused
        # compute excused minute set precisely (only the taken portions, earliest-first)
        excused_ranges = []
        remaining = allowance
        for (rs, re) in ranges_in_month:
            if remaining <= 0:
                break
            length = re - rs
            take = min(length, remaining)
            if take > 0:
                excused_ranges.append((rs, rs+take))
            remaining -= take

        down_time = 0
        incident_count = 0
        for (istart, iend) in incidents:
            # iend inclusive -> convert to exclusive
            iend_ex = iend + 1
            # intersect with month
            s_ = max(istart, mstart)
            e_ = min(iend_ex, mend)
            if s_ < e_:
                # count incident if first minute (istart) in month
                pass
            if mstart <= istart < mend:
                incident_count += 1
            if s_ < e_:
                # subtract excused portions within this intersection
                total_len = e_ - s_
                excused_in_incident = 0
                for (ers, ere) in excused_ranges:
                    xs = max(ers, s_)
                    xe = min(ere, e_)
                    if xs < xe:
                        excused_in_incident += (xe - xs)
                down_time += (total_len - excused_in_incident)

        avail = None
        if service_time > 0:
            avail = ((service_time - down_time) * 100000) // service_time

        months_out.append({
            "month": name,
            "incidents": incident_count,
            "excused": excused_count,
            "down": down_time,
            "availability": avail
        })

        total_service += service_time
        total_down += down_time

    overall = None
    if total_service > 0:
        overall = ((total_service - total_down) * 100000) // total_service

    return {"months": months_out, "overall": overall}
