from datetime import datetime, timedelta

def _parse(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M")

def solve(data):
    first = data["first_month"]
    months = data["months"]
    fy, fm = int(first[:4]), int(first[5:7])

    # Month index helpers
    month_list = []
    y, m = fy, fm
    for _ in range(months):
        month_list.append((y, m))
        m += 1
        if m > 12:
            m = 1
            y += 1

    def minute_index(dt):
        # minutes since epoch 2000-01-01 00:00
        base = datetime(2000, 1, 1)
        return int((dt - base).total_seconds() // 60)

    def month_range(y, m):
        start = datetime(y, m, 1)
        if m == 12:
            end = datetime(y + 1, 1, 1)
        else:
            end = datetime(y, m + 1, 1)
        return minute_index(start), minute_index(end)  # [start, end)

    # Global window of interest
    lo = min(month_range(y, m)[0] for y, m in month_list)
    hi = max(month_range(y, m)[1] for y, m in month_list)

    # Build coverage counts via events for probe reports
    # For each probe, merge its intervals (in half-open minute form [s, e+1))
    per_probe = {}
    for r in data["reports"]:
        s = minute_index(_parse(r["start"]))
        e = minute_index(_parse(r["end"])) + 1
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

    # Sweep to find bad intervals (coverage >= quorum)
    quorum = data["quorum"]
    bad = []
    if events:
        pts = sorted(events)
        cov = 0
        cur_start = None
        for i, p in enumerate(pts):
            prev = cov
            cov += events[p]
            if prev < quorum <= cov:
                cur_start = p
            elif prev >= quorum > cov:
                if cur_start is not None:
                    bad.append([cur_start, p])
                cur_start = None
        # coverage returns to 0 at the end, so no open interval remains

    # Merge stretches into incidents using join_gap
    join_gap = data["join_gap"]
    incidents = []
    for s, e in bad:
        if incidents and s - incidents[-1][1] <= join_gap:
            if e > incidents[-1][1]:
                incidents[-1][1] = e
        else:
            incidents.append([s, e])

    # Discard short incidents (length in minutes = e - s)
    min_length = data["min_length"]
    incidents = [inc for inc in incidents if inc[1] - inc[0] >= min_length]

    # Maintenance windows
    notice = data["notice"]
    excused_set_intervals = []
    for w in data["maintenance"]:
        ws = minute_index(_parse(w["start"]))
        we = minute_index(_parse(w["end"]))
        wa = minute_index(_parse(w["announced"]))
        if ws - wa >= notice * 60:
            excused_set_intervals.append((ws, we))
    excused_set_intervals.sort()
    ex_merged = []
    for s, e in excused_set_intervals:
        if ex_merged and s <= ex_merged[-1][1]:
            if e > ex_merged[-1][1]:
                ex_merged[-1][1] = e
        else:
            ex_merged.append([s, e])

    allowance = data["allowance"]

    def overlap_len(a, b, c, d):
        return max(0, min(b, d) - max(a, c))

    def incident_overlap(a, b):
        t = 0
        for s, e in incidents:
            t += overlap_len(a, b, s, e)
        return t

    def excused_in_range(a, b):
        t = 0
        for s, e in ex_merged:
            t += overlap_len(a, b, s, e)
        return t

    result_months = []
    tot_service = 0
    tot_down = 0
    for y, m in month_list:
        ms, me = month_range(y, m)
        ex_total = excused_in_range(ms, me)
        excused = min(ex_total, allowance)

        # Earliest `allowance` excused minutes within the month
        # Compute the excused minutes set in time order and take first `excused`
        # The excused minutes (up to allowance) are the earliest ones in the month.
        if excused >= ex_total:
            excused_ivs = [(max(s, ms), min(e, me)) for s, e in ex_merged
                           if min(e, me) > max(s, ms)]
        else:
            excused_ivs = []
            remaining = excused
            for s, e in ex_merged:
                a, b = max(s, ms), min(e, me)
                if b <= a:
                    continue
                take = min(b - a, remaining)
                if take > 0:
                    excused_ivs.append((a, a + take))
                    remaining -= take
                if remaining == 0:
                    break

        # Service time and down time: exclude excused minutes
        month_len = me - ms
        service = month_len - excused
        # Down minutes within month that are NOT excused
        down_total = incident_overlap(ms, me)
        down_excused = 0
        for ea, eb in excused_ivs:
            down_excused += incident_overlap(ea, eb)
        down = down_total - down_excused

        # Incidents starting in this month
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
