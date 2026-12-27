from datetime import datetime, timedelta

FMT = "%Y-%m-%d %H:%M"


def _parse(s):
    return datetime.strptime(s, FMT)


def _month_index(dt, first_y, first_m):
    return (dt.year - first_y) * 12 + (dt.month - first_m)


def solve(data):
    first_month = data["first_month"]
    months = int(data["months"])
    fy, fm = (int(x) for x in first_month.split("-"))
    quorum = int(data["quorum"])
    join_gap = int(data["join_gap"])
    min_length = int(data["min_length"])
    notice = int(data["notice"])
    allowance = int(data["allowance"])

    base = datetime(fy, fm, 1)
    # Work in integer minutes since base for the whole report range.
    # Compute end of report window.
    end_y = fy + (fm - 1 + months) // 12
    end_m = (fm - 1 + months) % 12 + 1
    report_end = datetime(end_y, end_m, 1)

    def to_min(dt):
        return int((dt - base).total_seconds() // 60)

    # ---- Incidents from reports (over all time) ----
    events = []  # (minute, delta, probe)
    per_probe = {}
    for r in data["reports"]:
        s = to_min(_parse(r["start"]))
        e = to_min(_parse(r["end"])) + 1  # half-open
        per_probe.setdefault(r["probe"], []).append((s, e))

    # Merge overlapping intervals per probe so each probe counts once.
    diff = {}
    for probe, ivs in per_probe.items():
        ivs.sort()
        merged = []
        for s, e in ivs:
            if merged and s <= merged[-1][1]:
                if e > merged[-1][1]:
                    merged[-1][1] = e
            else:
                merged.append([s, e])
        for s, e in merged:
            diff[s] = diff.get(s, 0) + 1
            diff[e] = diff.get(e, 0) - 1

    # Sweep to find bad stretches [s, e) where coverage >= quorum.
    points = sorted(diff)
    stretches = []
    cov = 0
    cur_start = None
    for i, p in enumerate(points):
        prev_bad = cur_start is not None
        cov += diff[p]
        now_bad = cov >= quorum
        if now_bad and not prev_bad:
            cur_start = p
        elif not now_bad and prev_bad:
            stretches.append([cur_start, p])
            cur_start = None
    # coverage ends at 0 eventually, so no open stretch remains.

    # Join stretches with gap <= join_gap into incidents.
    incidents = []
    for s, e in stretches:
        if incidents and s - incidents[-1][1] <= join_gap:
            incidents[-1][1] = e
        else:
            incidents.append([s, e])

    # Discard short incidents.
    incidents = [(s, e) for s, e in incidents if e - s >= min_length]

    # ---- Maintenance ----
    excused_intervals = []
    for w in data["maintenance"]:
        ws = _parse(w["start"])
        we = _parse(w["end"])
        wa = _parse(w["announced"])
        if (ws - wa) >= timedelta(hours=notice):
            excused_intervals.append((to_min(ws), to_min(we)))

    # Merge excused intervals.
    excused_intervals.sort()
    merged_ex = []
    for s, e in excused_intervals:
        if merged_ex and s <= merged_ex[-1][1]:
            if e > merged_ex[-1][1]:
                merged_ex[-1][1] = e
        else:
            merged_ex.append([s, e])

    # Month boundaries in minutes.
    month_bounds = []
    for k in range(months):
        y = fy + (fm - 1 + k) // 12
        m = (fm - 1 + k) % 12 + 1
        ms = to_min(datetime(y, m, 1))
        ny = fy + (fm - 1 + k + 1) // 12
        nm = (fm - 1 + k + 1) % 12 + 1
        me = to_min(datetime(ny, nm, 1))
        month_bounds.append((ms, me))

    def overlap(a, b, c, d):
        return max(0, min(b, d) - max(a, c))

    # Per-month excused minutes (earliest allowance minutes).
    excused_per_month = []
    excused_sets = []  # list of intervals actually excused per month
    for ms, me in month_bounds:
        # Collect intervals clipped to the month, in order.
        clipped = []
        for s, e in merged_ex:
            cs, ce = max(s, ms), min(e, me)
            if ce > cs:
                clipped.append((cs, ce))
        chosen = []
        remaining = allowance
        for cs, ce in clipped:
            if remaining <= 0:
                break
            take = min(ce - cs, remaining)
            chosen.append((cs, cs + take))
            remaining -= take
        excused_sets.append(chosen)
        excused_per_month.append(sum(e - s for s, e in chosen))

    # ---- Per-month calculations ----
    result_months = []
    tot_service = 0
    tot_down = 0
    for k in range(months):
        ms, me = month_bounds[k]
        y = fy + (fm - 1 + k) // 12
        m = (fm - 1 + k) % 12 + 1
        month_len = me - ms
        excused = excused_per_month[k]
        service = month_len - excused

        # Down minutes: incident minutes within month, minus excused overlap
        # (service time excludes excused minutes).
        down = 0
        for s, e in incidents:
            d_raw = overlap(s, e, ms, me)
            if d_raw == 0:
                continue
            down += d_raw
        # Subtract the portion of incident minutes that are excused.
        ex_in_down = 0
        for xs, xe in excused_sets[k]:
            for s, e in incidents:
                ex_in_down += overlap(s, e, xs, xe)
        down -= ex_in_down

        inc_count = sum(1 for s, e in incidents if ms <= s < me)

        if service > 0:
            avail = (service - down) * 100000 // service
        else:
            avail = None

        tot_service += service
        tot_down += down
        result_months.append({
            "month": f"{y:04d}-{m:02d}",
            "incidents": inc_count,
            "excused": excused,
            "down": down,
            "availability": avail,
        })

    if tot_service > 0:
        overall = (tot_service - tot_down) * 100000 // tot_service
    else:
        overall = None

    return {"months": result_months, "overall": overall}
