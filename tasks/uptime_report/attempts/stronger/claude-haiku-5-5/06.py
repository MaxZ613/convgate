from datetime import datetime, timedelta

def _parse(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M")

def solve(data):
    first_month = data["first_month"]
    months = int(data["months"])
    quorum = int(data["quorum"])
    join_gap = int(data["join_gap"])
    min_length = int(data["min_length"])
    notice = int(data["notice"])
    allowance = int(data["allowance"])

    fy, fm = map(int, first_month.split("-"))
    # Month list
    month_list = []
    y, m = fy, fm
    for _ in range(months):
        month_list.append((y, m))
        m += 1
        if m > 12:
            m = 1
            y += 1

    epoch = datetime(2000, 1, 1)

    def to_min(s):
        return int((_parse(s) - epoch).total_seconds() // 60)

    def month_start_min(y, m):
        return int((datetime(y, m, 1) - epoch).total_seconds() // 60)

    def next_month_start(y, m):
        if m == 12:
            return datetime(y + 1, 1, 1)
        return datetime(y, m + 1, 1)

    # Build coverage via sweep over probe reports.
    # Each probe: merge its own intervals so each probe counts at most once per minute.
    per_probe = {}
    for r in data["reports"]:
        s = to_min(r["start"])
        e = to_min(r["end"]) + 1  # half-open
        per_probe.setdefault(r["probe"], []).append((s, e))

    events = {}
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
            events[s] = events.get(s, 0) + 1
            events[e] = events.get(e, 0) - 1

    # Sweep to find bad stretches (half-open [s, e))
    bad = []
    cur = 0
    prev = None
    start_bad = None
    for t in sorted(events):
        if start_bad is not None and cur < quorum:
            bad.append([start_bad, t])
            start_bad = None
        cur += events[t]
        if cur >= quorum and start_bad is None:
            start_bad = t
    # Note: after the last event cur should be 0.

    # Merge stretches into incidents with join_gap
    incidents = []
    for s, e in bad:
        if incidents and s - incidents[-1][1] <= join_gap:
            incidents[-1][1] = e
        else:
            incidents.append([s, e])

    # Filter by min_length
    incidents = [[s, e] for s, e in incidents if e - s >= min_length]

    # Maintenance
    windows = []
    for w in data["maintenance"]:
        ws = to_min(w["start"])
        we = to_min(w["end"])
        wa = to_min(w["announced"])
        if ws - wa >= notice * 60:
            windows.append((ws, we))

    # Per-month computation
    result_months = []
    total_service = 0
    total_down = 0
    for (y, m) in month_list:
        ms = month_start_min(y, m)
        me = int((next_month_start(y, m) - epoch).total_seconds() // 60)
        month_len = me - ms

        # Excused minutes: union of valid windows restricted to month
        ivs = []
        for ws, we in windows:
            s = max(ws, ms)
            e = min(we, me)
            if s < e:
                ivs.append((s, e))
        ivs.sort()
        merged = []
        for s, e in ivs:
            if merged and s <= merged[-1][1]:
                if e > merged[-1][1]:
                    merged[-1][1] = e
            else:
                merged.append([s, e])
        union_len = sum(e - s for s, e in merged)
        excused_count = min(union_len, allowance)

        # Excused set: earliest `excused_count` minutes of the union
        excused_ivs = []
        remaining = excused_count
        for s, e in merged:
            if remaining <= 0:
                break
            take = min(e - s, remaining)
            excused_ivs.append((s, s + take))
            remaining -= take

        def excused_in(s, e):
            tot = 0
            for a, b in excused_ivs:
                lo = max(a, s)
                hi = min(b, e)
                if lo < hi:
                    tot += hi - lo
            return tot

        service = month_len - excused_count

        # Down minutes: incident minutes within month, minus excused minutes inside incidents
        down_total = 0
        for s, e in incidents:
            lo = max(s, ms)
            hi = min(e, me)
            if lo < hi:
                down_total += (hi - lo) - excused_in(lo, hi)

        inc_count = sum(1 for s, e in incidents if ms <= s < me)

        if service > 0:
            avail = (service - down_total) * 100000 // service
        else:
            avail = None

        total_service += service
        total_down += down_total

        result_months.append({
            "month": f"{y:04d}-{m:02d}",
            "incidents": inc_count,
            "excused": excused_count,
            "down": down_total,
            "availability": avail,
        })

    if total_service > 0:
        overall = (total_service - total_down) * 100000 // total_service
    else:
        overall = None

    return {"months": result_months, "overall": overall}
