from datetime import datetime, timedelta


def _parse(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M")


def _mi(dt):
    # minutes since epoch 2000-01-01 00:00
    base = datetime(2000, 1, 1)
    return int((dt - base).total_seconds() // 60)


def _to_dt(m):
    return datetime(2000, 1, 1) + timedelta(minutes=m)


def solve(data):
    first = data["first_month"]
    months = int(data["months"])
    reports = data.get("reports", [])
    quorum = int(data["quorum"])
    join_gap = int(data["join_gap"])
    min_length = int(data["min_length"])
    maintenance = data.get("maintenance", [])
    notice = int(data["notice"])
    allowance = int(data["allowance"])

    fy, fm = map(int, first.split("-"))
    # month boundaries in minutes
    month_starts = []
    y, m = fy, fm
    for _ in range(months):
        month_starts.append(_mi(datetime(y, m, 1)))
        m += 1
        if m > 12:
            m = 1
            y += 1
    end_y, end_m = y, m
    range_end = _mi(datetime(end_y, end_m, 1))  # exclusive
    month_labels = []
    y, m = fy, fm
    for _ in range(months):
        month_labels.append(f"{y:04d}-{m:02d}")
        m += 1
        if m > 12:
            m = 1
            y += 1

    # Probe coverage: build per-probe merged intervals (inclusive -> half-open)
    by_probe = {}
    for r in reports:
        s = _mi(_parse(r["start"]))
        e = _mi(_parse(r["end"])) + 1  # half-open
        by_probe.setdefault(r["probe"], []).append((s, e))

    # Merge per probe so each probe counts once per minute
    events = []
    for p, ivs in by_probe.items():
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

    # Sweep to find bad intervals (count >= quorum)
    events.sort(key=lambda x: (x[0], x[1]))  # process ends (-1) before starts at same time
    bad = []
    count = 0
    i = 0
    n = len(events)
    cur_start = None
    while i < n:
        t = events[i][0]
        while i < n and events[i][0] == t:
            count += events[i][1]
            i += 1
        if count >= quorum and cur_start is None:
            cur_start = t
        elif count < quorum and cur_start is not None:
            bad.append([cur_start, t])  # half-open
            cur_start = None
    # merge adjacent (should already be distinct, but ensure)
    stretches = []
    for s, e in bad:
        if stretches and s <= stretches[-1][1]:
            stretches[-1][1] = max(stretches[-1][1], e)
        else:
            stretches.append([s, e])

    # Group stretches into incidents: gap in minutes between stretches
    incidents = []
    for s, e in stretches:
        if incidents:
            gap = s - incidents[-1][1]
            if gap <= join_gap:
                incidents[-1][1] = e
                continue
        incidents.append([s, e])

    # Filter by min_length
    incidents = [[s, e] for s, e in incidents if (e - s) >= min_length]

    # Maintenance
    valid = []
    for w in maintenance:
        ws = _mi(_parse(w["start"]))
        we = _mi(_parse(w["end"]))
        an = _mi(_parse(w["announced"]))
        if ws - an >= notice * 60:
            valid.append((ws, we))
    # Merge valid windows into set of minutes (for counting per month)
    valid.sort()
    vmerged = []
    for s, e in valid:
        if vmerged and s <= vmerged[-1][1]:
            vmerged[-1][1] = max(vmerged[-1][1], e)
        else:
            vmerged.append([s, e])

    def overlap(a, b, c, d):
        return max(0, min(b, d) - max(a, c))

    result_months = []
    tot_service = 0
    tot_down = 0
    for idx in range(months):
        ms = month_starts[idx]
        me = month_starts[idx + 1] if idx + 1 < months else _mi(
            datetime(end_y, end_m, 1))
        if idx + 1 < months:
            me = month_starts[idx + 1]
        else:
            # compute next month start
            ny, nm = (fy, fm)
            yy, mm = fy, fm
            for _ in range(months):
                mm += 1
                if mm > 12:
                    mm = 1
                    yy += 1
            me = _mi(datetime(yy, mm, 1))
        length = me - ms

        # Excused minutes in this month (earliest `allowance` of valid window minutes)
        excused_total_in_month = 0
        excused_intervals = []
        for s, e in vmerged:
            a = max(s, ms)
            b = min(e, me)
            if a < b:
                excused_intervals.append((a, b))
                excused_total_in_month += b - a
        excused = min(excused_total_in_month, allowance)
        # Mark the earliest `excused` minutes
        excused_set_end = None
        remaining = excused
        excused_ivs = []
        for a, b in excused_intervals:
            if remaining <= 0:
                break
            take = min(b - a, remaining)
            excused_ivs.append((a, a + take))
            remaining -= take

        service = length - excused

        # Down time: minutes in incidents, excluding excused minutes
        down = 0
        for s, e in incidents:
            ov = overlap(s, e, ms, me)
            if ov <= 0:
                continue
            # subtract excused overlap with this incident
            ex = 0
            for a, b in excused_ivs:
                ex += overlap(s, e, a, b) if False else 0
            down_part = ov
            # subtract excused minutes inside [max(s,ms), min(e,me))
            lo = max(s, ms)
            hi = min(e, me)
            exc_inside = 0
            for a, b in excused_ivs:
                exc_inside += overlap(lo, hi, a, b)
            down += down_part - exc_inside

        # Incidents starting in this month
        inc_count = sum(1 for s, e in incidents if ms <= s < me)

        if service > 0:
            avail = (service - down) * 100000 // service
        else:
            avail = None

        tot_service += service
        tot_down += down
        result_months.append({
            "month": month_labels[idx],
            "incidents": inc_count,
            "excused": excused,
            "down": down,
            "availability": avail,
        })

    overall = ((tot_service - tot_down) * 100000 // tot_service
               if tot_service > 0 else None)
    return {"months": result_months, "overall": overall}
