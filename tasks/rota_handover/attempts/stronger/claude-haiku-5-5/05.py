from datetime import datetime, timedelta, date

def _parse_dt(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M")

def _fmt_dt(d):
    return d.strftime("%Y-%m-%dT%H:%M")

def solve(data):
    people = list(data["people"])
    first_day = date.fromisoformat(data["first_day"])
    hh, mm = map(int, data["handover"].split(":"))
    turn_days = int(data["turn_days"])
    turns = int(data["turns"])
    turn_len = timedelta(days=turn_days)
    start0 = datetime(first_day.year, first_day.month, first_day.day, hh, mm)

    # days off as set of (person, date)
    days_off = set()
    for d in data.get("days_off", []):
        days_off.add((d["person"], date.fromisoformat(d["date"])))

    def free_for(person, t_start, t_end):
        # check whether any day off of person intersects [t_start, t_end)
        # day off covers [date 00:00, date+1 00:00)
        d = t_start.date()
        last = (t_end - timedelta(minutes=1)).date() if t_end > t_start else d
        cur = d
        while cur <= last:
            if (person, cur) in days_off:
                return False
            cur = cur + timedelta(days=1)
        return True

    # turn intervals
    tstart = [None] * (turns + 1)
    tend = [None] * (turns + 1)
    for i in range(1, turns + 1):
        tstart[i] = start0 + turn_len * (i - 1)
        tend[i] = tstart[i] + turn_len

    # planning
    queue = list(people)
    assign = [None] * (turns + 1)  # person or None
    for i in range(1, turns + 1):
        prev = assign[i - 1] if i > 1 else None
        chosen_idx = None
        for idx, p in enumerate(queue):
            if p == prev:
                continue
            if not free_for(p, tstart[i], tend[i]):
                continue
            chosen_idx = idx
            break
        if chosen_idx is not None:
            p = queue.pop(chosen_idx)
            queue.append(p)
            assign[i] = p
        else:
            assign[i] = None

    # swaps
    for a, b in data.get("swaps", []):
        pa = assign[a]
        pb = assign[b]
        # new assignment: a gets pb, b gets pa
        ok = True
        if pb is not None and not free_for(pb, tstart[a], tend[a]):
            ok = False
        if pa is not None and not free_for(pa, tstart[b], tend[b]):
            ok = False
        if ok:
            assign[a], assign[b] = pb, pa

    # covers: list of (start, end, person), later overrides earlier
    covers = []
    for c in data.get("covers", []):
        covers.append((_parse_dt(c["start"]), _parse_dt(c["end"]), c["person"]))

    rep_start = _parse_dt(data["report"]["start"])
    rep_end = _parse_dt(data["report"]["end"])

    # Build breakpoints
    points_set = {rep_start, rep_end}
    for i in range(1, turns + 1):
        for t in (tstart[i], tend[i]):
            if rep_start < t < rep_end:
                points_set.add(t)
    for s, e, _ in covers:
        for t in (s, e):
            if rep_start < t < rep_end:
                points_set.add(t)
    pts = sorted(points_set)

    def who_at(t):
        # cover: latest in list covering t
        for s, e, p in reversed(covers):
            if s <= t < e:
                return p
        # turn
        if t < start0:
            return None
        idx = int((t - start0) / turn_len) + 1
        if idx > turns:
            return None
        return assign[idx]

    # segments
    segs = []
    for k in range(len(pts) - 1):
        a, b = pts[k], pts[k + 1]
        segs.append((a, b, who_at(a)))

    # merge stretches
    stretches = []
    for a, b, p in segs:
        if stretches and stretches[-1][2] == p:
            stretches[-1][1] = b
        else:
            stretches.append([a, b, p])

    # points
    pointsd = {p: 0 for p in people}
    import math
    for a, b, p in stretches:
        if p is None:
            continue
        total = 0.0
        # compute weighted minutes: weekend counted twice, by calendar date
        cur = a
        mins = 0
        while cur < b:
            nxt_day = datetime(cur.year, cur.month, cur.day) + timedelta(days=1)
            seg_end = min(nxt_day, b)
            m = int((seg_end - cur).total_seconds() // 60)
            mult = 2 if cur.weekday() >= 5 else 1
            mins += m * mult
            cur = seg_end
        hours_points = math.ceil(mins / 60)
        pointsd[p] += hours_points

    out_stretches = []
    for a, b, p in stretches:
        out_stretches.append({"start": _fmt_dt(a), "end": _fmt_dt(b), "person": p})

    order = {p: i for i, p in enumerate(people)}
    pts_list = sorted(people, key=lambda p: (-pointsd[p], order[p]))
    points = [{"person": p, "points": int(pointsd[p])} for p in pts_list]

    return {"stretches": out_stretches, "points": points}
