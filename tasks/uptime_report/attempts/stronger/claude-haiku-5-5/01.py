from datetime import datetime, timedelta


def _parse(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M")


def solve(data):
    first_month = data["first_month"]
    months = data["months"]
    quorum = data["quorum"]
    join_gap = data["join_gap"]
    min_length = data["min_length"]
    notice = data["notice"]
    allowance = data["allowance"]

    fy, fm = map(int, first_month.split("-"))
    month_keys = []
    y, m = fy, fm
    for _ in range(months):
        month_keys.append(f"{y:04d}-{m:02d}")
        m += 1
        if m > 12:
            m = 1
            y += 1

    # Work on a minute index: minutes since a fixed epoch (2000-01-01 00:00)
    epoch = datetime(2000, 1, 1)

    def to_idx(t):
        return int((_parse(t) - epoch).total_seconds() // 60)

    # Month boundaries in minute indices
    month_start = []
    month_end = []
    for key in month_keys:
        yy, mm = map(int, key.split("-"))
        ms = datetime(yy, mm, 1)
        if mm == 12:
            me = datetime(yy + 1, 1, 1)
        else:
            me = datetime(yy, mm + 1, 1)
        month_start.append(int((ms - epoch).total_seconds() // 60))
        month_end.append(int((me - epoch).total_seconds() // 60))

    lo = month_start[0] if month_start else 0
    hi = month_end[-1] if month_end else 0

    # Incidents: sweep events per probe-coverage
    # Build per-probe merged intervals (half-open [s, e+1))
    probe_intervals = {}
    for r in data["reports"]:
        s = to_idx(r["start"])
        e = to_idx(r["end"]) + 1
        probe_intervals.setdefault(r["probe"], []).append((s, e))

    events = []
    for probe, ivs in probe_intervals.items():
        ivs.sort()
        merged = []
        for s, e in ivs:
            if merged and s <= merged[-1][1]:
                if e > merged[-1][1]:
                    merged[-1][1] = e
            else:
                merged.append([s, e])
        for s, e in merged:
            events.append((s, 1))
            events.append((e, -1))
    events.sort(key=lambda x: (x[0], x[1]))

    # Sweep to find bad stretches [a, b)
    bad = []
    count = 0
    i = 0
    cur_start = None
    n = len(events)
    while i < n:
        t = events[i][0]
        while i < n and events[i][0] == t:
            count += events[i][1]
            i += 1
        if count >= quorum:
            if cur_start is None:
                cur_start = t
        else:
            if cur_start is not None:
                bad.append([cur_start, t])
                cur_start = None
    # cur_start should be None at end since all intervals close

    # Merge stretches with gaps <= join_gap (gap = number of minutes between)
    incidents = []
    for a, b in bad:
        if incidents and a - incidents[-1][1] <= join_gap:
            incidents[-1][1] = b
        else:
            incidents.append([a, b])

    # Discard short incidents (length in minutes = b - a)
    incidents = [inc for inc in incidents if inc[1] - inc[0] >= min_length]

    # Maintenance
    notice_min = notice * 60
    valid = []
    for w in data["maintenance"]:
        s = to_idx(w["start"])
        e = to_idx(w["end"])
        ann = to_idx(w["announced"])
        if s - ann >= notice_min:
            valid.append((s, e))
    valid.sort()
    vmerged = []
    for s, e in valid:
        if vmerged and s <= vmerged[-1][1]:
            if e > vmerged[-1][1]:
                vmerged[-1][1] = e
        else:
            vmerged.append([s, e])

    def overlap(a, b, c, d):
        return max(0, min(b, d) - max(a, c))

    result_months = []
    total_service = 0
    total_down = 0
    for k in range(months):
        ms, me = month_start[k], month_end[k]
        length = me - ms
        # excused minutes in this month from valid windows
        covered = 0
        # build excused ranges in order within month
        excused_ranges = []
        for s, e in vmerged:
            a = max(s, ms)
            b = min(e, me)
            if a < b:
                excused_ranges.append((a, b))
        excused_total = sum(b - a for a, b in excused_ranges)
        if excused_total > allowance:
            # keep earliest `allowance` minutes
            remaining = allowance
            kept = []
            for a, b in excused_ranges:
                if remaining <= 0:
                    break
                take = min(b - a, remaining)
                kept.append((a, a + take))
                remaining -= take
            excused_ranges = kept
            excused = allowance
        else:
            excused = excused_total

        service = length - excused

        # down time: incident minutes not excused
        down = 0
        inc_count = 0
        for a, b in incidents:
            if ms <= a < me:
                inc_count += 1
            ov = overlap(a, b, ms, me)
            if ov:
                # subtract excused minutes inside the incident
                exc_in = 0
                for ea, eb in excused_ranges:
                    exc_in += overlap(a, b, ea, eb)
                down += ov - exc_in
        # Note: excused minutes subtracted above; service time excludes excused
        if service > 0:
            avail = (service - down) * 100000 // service
        else:
            avail = None
        total_service += service
        total_down += down
        result_months.append({
            "month": month_keys[k],
            "incidents": inc_count,
            "excused": excused,
            "down": down,
            "availability": avail,
        })

    if total_service > 0:
        overall = (total_service - total_down) * 100000 // total_service
    else:
        overall = None

    return {"months": result_months, "overall": overall}
