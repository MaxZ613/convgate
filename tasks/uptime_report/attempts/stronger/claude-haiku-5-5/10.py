from datetime import datetime, timedelta

FMT = "%Y-%m-%d %H:%M"


def _parse(s):
    return datetime.strptime(s, FMT)


def _mins(dt):
    return int((dt - EPOCH).total_seconds() // 60)


EPOCH = datetime(2000, 1, 1)


def _month_index(y, m):
    return (y - 2000) * 12 + (m - 1)


def solve(data):
    first_month = data["first_month"]
    months = data["months"]
    fy, fm = int(first_month[:4]), int(first_month[5:7])
    first_idx = _month_index(fy, fm)

    # Month boundaries in minutes since EPOCH
    bounds = []
    for k in range(months + 1):
        idx = first_idx + k
        y = 2000 + idx // 12
        m = idx % 12 + 1
        bounds.append(_mins(datetime(y, m, 1)))
    range_start = bounds[0]
    range_end = bounds[-1]  # exclusive

    quorum = data["quorum"]
    join_gap = data["join_gap"]
    min_length = data["min_length"]
    notice = data["notice"]
    allowance = data["allowance"]

    # Build per-probe coverage intervals as half-open [s, e+1)
    events = []  # (position, delta)
    per_probe = {}
    for r in data["reports"]:
        s = _mins(_parse(r["start"]))
        e = _mins(_parse(r["end"])) + 1
        per_probe.setdefault(r["probe"], []).append((s, e))

    # Merge each probe's intervals so a probe counts once per minute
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
            events.append((s, 1))
            events.append((e, -1))

    events.sort()

    # Sweep to find bad stretches [a, b) where count >= quorum
    stretches = []
    count = 0
    i = 0
    n = len(events)
    cur_start = None
    while i < n:
        pos = events[i][0]
        while i < n and events[i][0] == pos:
            count += events[i][1]
            i += 1
        if count >= quorum:
            if cur_start is None:
                cur_start = pos
        else:
            if cur_start is not None:
                stretches.append([cur_start, pos])
                cur_start = None

    # Merge stretches with gap <= join_gap into incidents
    incidents = []
    for a, b in stretches:
        if incidents and a - incidents[-1][1] <= join_gap:
            incidents[-1][1] = b
        else:
            incidents.append([a, b])

    # Discard short incidents
    incidents = [(a, b) for a, b in incidents if b - a >= min_length]

    # Maintenance windows
    valid = []
    for w in data["maintenance"]:
        ws = _mins(_parse(w["start"]))
        we = _mins(_parse(w["end"]))
        wa = _mins(_parse(w["announced"]))
        if ws - wa >= notice * 60:
            valid.append((ws, we))

    # Excused minutes: per month, earliest `allowance` of valid-covered minutes
    # Compute union of valid windows as sorted disjoint intervals
    valid.sort()
    vmerged = []
    for s, e in valid:
        if vmerged and s <= vmerged[-1][1]:
            if e > vmerged[-1][1]:
                vmerged[-1][1] = e
        else:
            vmerged.append([s, e])

    def clip(intervals, lo, hi):
        out = []
        for s, e in intervals:
            s2, e2 = max(s, lo), min(e, hi)
            if s2 < e2:
                out.append((s2, e2))
        return out

    def total(intervals):
        return sum(e - s for s, e in intervals)

    # Per-month results
    month_results = []
    total_service = 0
    total_down = 0
    for k in range(months):
        lo, hi = bounds[k], bounds[k + 1]
        cov = clip(vmerged, lo, hi)
        # Earliest `allowance` minutes
        excused_iv = []
        remaining = allowance
        for s, e in cov:
            if remaining <= 0:
                break
            take = min(e - s, remaining)
            excused_iv.append((s, s + take))
            remaining -= take
        excused = total(excused_iv)
        month_len = hi - lo
        service = month_len - excused

        # Down time: incidents intersecting month minus excused minutes
        down = 0
        inc_count = 0
        for a, b in incidents:
            if lo <= a < hi:
                inc_count += 1
            ca, cb = max(a, lo), min(b, hi)
            if ca < cb:
                # subtract excused overlap
                ov = 0
                for es, ee in excused_iv:
                    x, y = max(es, ca), min(ee, cb)
                    if x < y:
                        ov += y - x
                down += (cb - ca) - ov

        if service > 0:
            avail = (service - down) * 100000 // service
        else:
            avail = None

        y = 2000 + (first_idx + k) // 12
        m = (first_idx + k) % 12 + 1
        month_results.append({
            "month": f"{y:04d}-{m:02d}",
            "incidents": inc_count,
            "excused": excused,
            "down": down,
            "availability": avail,
        })
        total_service += service
        total_down += down

    if total_service > 0:
        overall = (total_service - total_down) * 100000 // total_service
    else:
        overall = None

    return {"months": month_results, "overall": overall}
