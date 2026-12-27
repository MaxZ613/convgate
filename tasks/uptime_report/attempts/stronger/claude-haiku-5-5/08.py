from datetime import datetime, timedelta


def _parse(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M")


def _minute_index(dt, origin):
    return int((dt - origin).total_seconds() // 60)


def solve(data):
    first_month = data["first_month"]
    months = int(data["months"])
    reports = data.get("reports", [])
    quorum = int(data["quorum"])
    join_gap = int(data["join_gap"])
    min_length = int(data["min_length"])
    maintenance = data.get("maintenance", [])
    notice = int(data["notice"])
    allowance = int(data["allowance"])

    fy, fm = map(int, first_month.split("-"))

    # Month boundaries as datetimes
    month_starts = []
    y, m = fy, fm
    for _ in range(months):
        month_starts.append(datetime(y, m, 1))
        m += 1
        if m > 12:
            m = 1
            y += 1
    end_boundary = datetime(y, m, 1)  # start of month after report
    origin = month_starts[0]
    total_minutes = _minute_index(end_boundary, origin)

    def month_of_index(idx):
        # index relative to origin; find month position
        dt = origin + timedelta(minutes=idx)
        return (dt.year - fy) * 12 + (dt.month - fm)

    # Compute per-minute coverage via event sweep over the whole range.
    # Clip reports to [0, total_minutes)
    events = {}  # position -> list of (delta, probe)
    per_probe = {}
    for r in reports:
        s = _minute_index(_parse(r["start"]), origin)
        e = _minute_index(_parse(r["end"]), origin) + 1  # end inclusive
        if e <= s:
            continue
        per_probe.setdefault(r["probe"], []).append((s, e))

    # Merge each probe's intervals so a probe counts once per minute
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

    # Sweep to find bad stretches (minutes with count >= quorum)
    points = sorted(diff.keys())
    bad = []  # list of [start, end) bad stretches
    cur = 0
    prev = None
    active_start = None
    for p in points:
        if active_start is not None and cur >= quorum:
            pass
        # state before point p applies on [prev, p)
        if prev is not None and cur >= quorum:
            if active_start is None:
                active_start = prev
        elif active_start is not None:
            bad.append([active_start, prev])
            active_start = None
        cur += diff[p]
        prev = p
        if cur < quorum and active_start is not None:
            bad.append([active_start, p])
            active_start = None
    if active_start is not None and prev is not None:
        bad.append([active_start, prev])

    # Clean up: remove zero-length, and handle state properly
    stretches = [[s, e] for s, e in bad if e > s]

    # Group into incidents by join_gap
    incidents = []
    for s, e in stretches:
        if incidents and s - incidents[-1][1] <= join_gap:
            if e > incidents[-1][1]:
                incidents[-1][1] = e
        else:
            incidents.append([s, e])

    # Discard short incidents
    incidents = [[s, e] for s, e in incidents if e - s >= min_length]

    # Maintenance windows
    excused_flags = bytearray(max(total_minutes, 0))
    for w in maintenance:
        ws = _parse(w["start"])
        we = _parse(w["end"])
        wa = _parse(w["announced"])
        if (ws - wa) < timedelta(hours=notice):
            continue
        a = _minute_index(ws, origin)
        b = _minute_index(we, origin)
        a = max(a, 0)
        b = min(b, total_minutes)
        for i in range(a, b):
            excused_flags[i] = 1

    # Per-month computation
    month_excused_candidates = [[] for _ in range(months)]
    # Collect excused minutes per month
    excused_per_month = [0] * months
    # Excused minutes list per month (for earliest allowance)
    # Count excused minutes per month first
    for i in range(total_minutes):
        if excused_flags[i]:
            mi = month_of_index(i)
            if 0 <= mi < months:
                excused_per_month[mi] += 1

    # Determine which excused minutes are actually excused (earliest allowance per month)
    excused_taken = [0] * months
    actually_excused = bytearray(total_minutes)
    for i in range(total_minutes):
        if excused_flags[i]:
            mi = month_of_index(i)
            if 0 <= mi < months and excused_taken[mi] < allowance:
                excused_taken[mi] += 1
                actually_excused[i] = 1

    # Down minutes mask
    down = bytearray(total_minutes)
    for s, e in incidents:
        for i in range(max(s, 0), min(e, total_minutes)):
            down[i] = 1

    # Incident starts per month
    incident_count = [0] * months
    for s, e in incidents:
        if 0 <= s < total_minutes:
            mi = month_of_index(s)
            if 0 <= mi < months:
                incident_count[mi] += 1

    # Service time and down time per month
    service = [0] * months
    down_count = [0] * months
    for i in range(total_minutes):
        mi = month_of_index(i)
        if not (0 <= mi < months):
            continue
        if actually_excused[i]:
            continue
        service[mi] += 1
        if down[i]:
            down_count[mi] += 1

    result_months = []
    tot_service = 0
    tot_down = 0
    for mi in range(months):
        s = service[mi]
        d = down_count[mi]
        tot_service += s
        tot_down += d
        if s == 0:
            avail = None
        else:
            avail = ((s - d) * 100000) // s
        ym = f"{month_starts[mi].year:04d}-{month_starts[mi].month:02d}"
        result_months.append({
            "month": ym,
            "incidents": incident_count[mi],
            "excused": excused_taken[mi],
            "down": d,
            "availability": avail,
        })

    if tot_service == 0:
        overall = None
    else:
        overall = ((tot_service - tot_down) * 100000) // tot_service

    return {"months": result_months, "overall": overall}
