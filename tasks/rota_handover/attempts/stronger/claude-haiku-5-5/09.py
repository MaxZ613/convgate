from datetime import datetime, timedelta, date


def solve(data):
    people = list(data["people"])
    first_day = date.fromisoformat(data["first_day"])
    hh, mm = map(int, data["handover"].split(":"))
    turn_days = int(data["turn_days"])
    turns = int(data["turns"])

    base = datetime(first_day.year, first_day.month, first_day.day, hh, mm)
    turn_len = timedelta(days=turn_days)

    # Turn intervals (1-indexed list position 0..turns-1)
    turn_start = [base + i * turn_len for i in range(turns)]
    turn_end = [turn_start[i] + turn_len for i in range(turns)]

    days_off = {}
    for d in data.get("days_off", []):
        days_off.setdefault(d["person"], set()).add(date.fromisoformat(d["date"]))

    def free_for(person, i):
        off = days_off.get(person)
        if not off:
            return True
        # turn covers [turn_start, turn_end); check each calendar day touched
        s = turn_start[i]
        e = turn_end[i]
        d = s.date()
        last = (e - timedelta(minutes=1)).date()
        while d <= last:
            if d in off:
                return False
            d += timedelta(days=1)
        return True

    # Planning
    queue = list(people)
    assign = [None] * turns  # person or None
    for i in range(turns):
        prev = assign[i - 1] if i > 0 else None
        chosen_idx = None
        for idx, p in enumerate(queue):
            if p == prev:
                continue
            if not free_for(p, i):
                continue
            chosen_idx = idx
            break
        if chosen_idx is not None:
            p = queue.pop(chosen_idx)
            queue.append(p)
            assign[i] = p
        else:
            assign[i] = None

    # Swaps
    for a, b in data.get("swaps", []):
        ia, ib = a - 1, b - 1
        pa, pb = assign[ia], assign[ib]
        # After exchange: turn ia gets pb, turn ib gets pa
        ok = True
        if pb is not None and not free_for(pb, ia):
            ok = False
        if pa is not None and not free_for(pa, ib):
            ok = False
        if not ok:
            continue
        assign[ia], assign[ib] = pb, pa

    # Build base timeline: piecewise on-call over the rota
    report_s = datetime.fromisoformat(data["report"]["start"])
    report_e = datetime.fromisoformat(data["report"]["end"])

    covers = data.get("covers", [])
    cover_list = [
        (datetime.fromisoformat(c["start"]), datetime.fromisoformat(c["end"]), c["person"])
        for c in data.get("covers", [])
    ]

    # Collect breakpoints
    points_set = {report_s, report_e}
    for s in turn_start:
        points_set.add(s)
    for e in turn_end:
        points_set.add(e)
    for cs, ce, _ in cover_list:
        points_set.add(cs)
        points_set.add(ce)
    bps = sorted(t for t in points_set if report_s <= t <= report_e)

    def holder_at(t):
        # cover precedence: latest in list wins
        for cs, ce, p in reversed(cover_list):
            if cs <= t < ce:
                return p
        # turn
        for i in range(turns):
            if turn_start[i] <= t < turn_end[i]:
                return assign[i]
        return None

    # Segments between consecutive breakpoints
    segs = []
    for k in range(len(bps) - 1):
        s, e = bps[k], bps[k + 1]
        if s >= e:
            continue
        segs.append((s, e, holder_at(s)))

    # Merge consecutive same-person segments
    stretches = []
    for s, e, p in segs:
        if stretches and stretches[-1][2] == p and stretches[-1][1] == s:
            stretches[-1] = [stretches[-1][0], e, p]
        else:
            stretches.append([s, e, p])

    # Points
    pts = {p: 0 for p in people}
    out_stretches = []
    for s, e, p in stretches:
        out_stretches.append({
            "start": s.strftime("%Y-%m-%dT%H:%M"),
            "end": e.strftime("%Y-%m-%dT%H:%M"),
            "person": p,
        })
        if p is None:
            continue
        # weight: hours, weekend hours counted twice
        total = 0.0
        cur = s
        while cur < e:
            day_end = datetime(cur.year, cur.month, cur.day) + timedelta(days=1)
            seg_end = min(day_end, e)
            hours = (seg_end - cur).total_seconds() / 3600.0
            mult = 2 if cur.weekday() >= 5 else 1
            total += hours * mult
            cur = seg_end
        import math
        pts[p] += math.ceil(total - 1e-9)

    order = {p: i for i, p in enumerate(people)}
    points_out = [
        {"person": p, "points": pts[p]}
        for p in sorted(people, key=lambda x: (-pts[x], order[x]))
    ]

    return {"stretches": out_stretches, "points": points_out}
