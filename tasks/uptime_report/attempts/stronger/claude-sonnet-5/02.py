from datetime import datetime, timedelta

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

    def parse(t):
        return datetime.strptime(t, "%Y-%m-%d %H:%M")

    def to_minute(dt, epoch):
        return int((dt - epoch).total_seconds() // 60)

    # determine epoch: earliest possible relevant time
    # we need a common reference point; use a fixed early date
    epoch = datetime(2000, 1, 1)

    def min_idx(t):
        return to_minute(parse(t), epoch)

    # Build list of month boundaries
    fy, fm = map(int, first_month.split("-"))
    month_starts = []
    y, m = fy, fm
    for i in range(months_n):
        month_starts.append(datetime(y, m, 1))
        m += 1
        if m == 13:
            m = 1
            y += 1
    month_ends = []
    for i in range(months_n):
        y2, m2 = month_starts[i].year, month_starts[i].month
        m2 += 1
        if m2 == 13:
            m2 = 1
            y2 += 1
        month_ends.append(datetime(y2, m2, 1))

    month_start_idx = [to_minute(ms, epoch) for ms in month_starts]
    month_end_idx = [to_minute(me, epoch) for me in month_ends]  # exclusive

    # Determine overall range needed for bad-minute computation
    if reports:
        all_starts = [min_idx(r["start"]) for r in reports]
        all_ends = [min_idx(r["end"]) for r in reports]  # inclusive end
        min_t = min(all_starts)
        max_t = max(all_ends)
    else:
        min_t = 0
        max_t = -1

    if max_t < min_t:
        # no reports, no bad minutes
        incidents = []
    else:
        length = max_t - min_t + 1
        # use difference array for counts
        diff = [0] * (length + 1)
        for r in reports:
            s = min_idx(r["start"]) - min_t
            e = min_idx(r["end"]) - min_t  # inclusive
            if e < s:
                continue
            diff[s] += 1
            diff[e + 1] -= 1
        bad = [False] * length
        cur = 0
        for i in range(length):
            cur += diff[i]
            if cur >= quorum:
                bad[i] = True

        # find stretches
        stretches = []
        i = 0
        while i < length:
            if bad[i]:
                j = i
                while j < length and bad[j]:
                    j += 1
                stretches.append((i, j - 1))  # inclusive, relative to min_t
                i = j
            else:
                i += 1

        # join stretches with gap <= join_gap
        incidents_rel = []
        if stretches:
            cur_start, cur_end = stretches[0]
            for k in range(1, len(stretches)):
                s, e = stretches[k]
                gap = s - cur_end - 1
                if gap <= join_gap:
                    cur_end = e
                else:
                    incidents_rel.append((cur_start, cur_end))
                    cur_start, cur_end = s, e
            incidents_rel.append((cur_start, cur_end))

        # filter by min_length and convert to absolute minute indices
        incidents = []
        for (s, e) in incidents_rel:
            ln = e - s + 1
            if ln >= min_length:
                incidents.append((s + min_t, e + min_t))

    # Now compute valid maintenance windows
    valid_windows = []
    for w in maintenance:
        start = parse(w["start"])
        end = parse(w["end"])
        announced = parse(w["announced"])
        # notice hours before start
        required = start - timedelta(hours=notice)
        if announced <= required:
            s_idx = to_minute(start, epoch)
            e_idx = to_minute(end, epoch)  # exclusive
            if e_idx > s_idx:
                valid_windows.append((s_idx, e_idx))

    # For each month, compute excused minutes set size (not full set, just count and which are excused)
    # We need union of maintenance windows restricted to month, then first `allowance` minutes excused.
    # Build per-month result
    months_out = []
    total_service = 0
    total_down = 0

    for mi in range(months_n):
        ms = month_start_idx[mi]
        me = month_end_idx[mi]  # exclusive
        month_len = me - ms

        # Build sorted list of maintenance minutes covered in this month (union)
        # Collect intervals clipped to month
        intervals = []
        for (s, e) in valid_windows:
            cs = max(s, ms)
            ce = min(e, me)
            if ce > cs:
                intervals.append((cs, ce))
        intervals.sort()
        # merge
        merged = []
        for (s, e) in intervals:
            if merged and s <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], e))
            else:
                merged.append((s, e))

        # total maintenance minutes
        total_maint = sum(e - s for s, e in merged)
        excused_count = min(total_maint, allowance)

        # determine which minutes get excused: earliest `excused_count` minutes among merged intervals
        excused_intervals = []
        remaining = excused_count
        for (s, e) in merged:
            if remaining <= 0:
                break
            length_int = e - s
            take = min(length_int, remaining)
            excused_intervals.append((s, s + take))
            remaining -= take

        service_time = month_len - excused_count

        # compute down time: incidents overlapping with month, minus overlap with excused intervals
        down_time = 0
        incident_count = 0
        for (s, e) in incidents:
            # incident inclusive [s, e]
            inc_start = s
            inc_end = e + 1  # exclusive
            if inc_start < me and inc_end > ms:
                if inc_start >= ms and inc_start < me:
                    incident_count += 1
                # overlap with month
                os = max(inc_start, ms)
                oe = min(inc_end, me)
                if oe > os:
                    # subtract excused overlap
                    excused_overlap = 0
                    for (es, ee) in excused_intervals:
                        ov_s = max(os, es)
                        ov_e = min(oe, ee)
                        if ov_e > ov_s:
                            excused_overlap += ov_e - ov_s
                    down_time += (oe - os) - excused_overlap

        if service_time > 0:
            avail = ((service_time - down_time) * 100000) // service_time
        else:
            avail = None

        total_service += service_time
        total_down += down_time

        month_name = f"{month_starts[mi].year:04d}-{month_starts[mi].month:02d}"
        months_out.append({
            "month": month_name,
            "incidents": incident_count,
            "excused": excused_count,
            "down": down_time,
            "availability": avail
        })

    if total_service > 0:
        overall = ((total_service - total_down) * 100000) // total_service
    else:
        overall = None

    return {"months": months_out, "overall": overall}
