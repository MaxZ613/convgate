from datetime import datetime, timedelta


def _parse(t):
    return datetime.strptime(t, "%Y-%m-%d %H:%M")


def _minute_index(dt, base):
    return int((dt - base).total_seconds() // 60)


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

    # Month boundaries as datetimes
    month_starts = []
    y, m = fy, fm
    for _ in range(months_n):
        month_starts.append(datetime(y, m, 1))
        m += 1
        if m > 12:
            m = 1
            y += 1
    month_ends = month_starts[1:] + [datetime(y, m, 1)]

    # Work in minutes relative to the epoch of the report window start
    base = month_starts[0]
    total_minutes = _minute_index(month_ends[-1], base)

    # ---- Incidents from reports (all time, before division into months) ----
    # Use sweep over events for each probe-set coverage count.
    # Coverage count per minute: number of distinct probes covering it.
    # Per probe, merge its reports first so overlapping reports of one probe count once.
    by_probe = {}
    for r in reports:
        s = _minute_index(_parse(r["start"]), base)
        e = _minute_index(_parse(r["end"]), base)  # inclusive end minute
        by_probe.setdefault(r["probe"], []).append((s, e + 1))  # half-open

    events = {}
    for probe, ivs in by_probe.items():
        ivs.sort()
        merged = []
        for s, e in ivs:
            if merged and s <= merged[-1][1]:
                if e > merged[-1][1]:
                    merged[-1][1] = e
            else:
                merged.append([s, e])
        for s, e in merged:
            events[s] = events.get(s, 0) + 1
            events[e] = events.get(e, 0) - 1

    # Build bad-minute stretches [s, e) where count >= quorum
    stretches = []
    if events:
        points = sorted(events)
        count = 0
        cur_start = None
        for i, p in enumerate(points):
            count += events[p]
            bad_now = count >= quorum
            if bad_now and cur_start is None:
                cur_start = p
            elif not bad_now and cur_start is not None:
                stretches.append([cur_start, p])
                cur_start = None
        # count returns to 0 at the end, so cur_start is closed

    # Merge stretches into incidents
    incidents = []
    for s, e in stretches:
        if incidents and s - incidents[-1][1] <= join_gap:
            incidents[-1][1] = e
        else:
            incidents.append([s, e])

    # Discard short incidents
    incidents = [(s, e) for s, e in incidents if e - s >= min_length]

    # ---- Maintenance ----
    valid_windows = []
    for w in maintenance:
        ws = _parse(w["start"])
        we = _parse(w["end"])
        wa = _parse(w["announced"])
        if ws - wa >= timedelta(hours=notice):
            valid_windows.append((
                _minute_index(ws, base),
                _minute_index(we, base),
            ))

    # Per-month results
    result_months = []
    total_service = 0
    total_down = 0

    for idx in range(months_n):
        ms = _minute_index(month_starts[idx], base)
        me = _minute_index(month_ends[idx], base)
        length = me - ms

        # Excused minutes: union of valid windows restricted to this month
        cover = []
        for ws, we in valid_windows:
            a = max(ws, ms)
            b = min(we, me)
            if a < b:
                cover.append((a, b))
        cover.sort()
        union = []
        for a, b in cover:
            if union and a <= union[-1][1]:
                if b > union[-1][1]:
                    union[-1][1] = b
            else:
                union.append([a, b])
        total_cov = sum(b - a for a, b in union)
        excused_count = min(total_cov, allowance)

        # Earliest `excused_count` minutes of the union are excused
        excused_intervals = []
        remaining = excused_count
        for a, b in union:
            if remaining <= 0:
                break
            take = min(b - a, remaining)
            excused_intervals.append((a, a + take))
            remaining -= take

        excused = excused_count
        service = length - excused

        # Down minutes: incident minutes within the month, minus excused ones
        down = 0
        inc_count = 0
        for s, e in incidents:
            if ms <= s < me:
                inc_count += 1
            # incident intersection with month
            a = max(s, ms)
            b = min(e, me)
            if a < b:
                seg = b - a
                # subtract excused overlap
                ov = 0
                for ea, eb in excused_intervals:
                    x = max(a, ea)
                    y2 = min(b, eb)
                    if x < y2:
                        ov += y2 - x
                down += seg - ov

        if service > 0:
            avail = (service - down) * 100000 // service
        else:
            avail = None

        total_service += service
        total_down += down

        result_months.append({
            "month": f"{month_starts[idx].year:04d}-{month_starts[idx].month:02d}",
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
