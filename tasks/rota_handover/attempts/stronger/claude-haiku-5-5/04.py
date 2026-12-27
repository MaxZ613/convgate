from datetime import datetime, date, timedelta

def solve(data):
    people = list(data["people"])
    first_day = date.fromisoformat(data["first_day"])
    hh, mm = map(int, data["handover"].split(":"))
    turn_days = int(data["turn_days"])
    turns = int(data["turns"])

    base = datetime(first_day.year, first_day.month, first_day.day, hh, mm)
    turn_len = timedelta(days=turn_days)

    def turn_start(k):  # k is 1-based
        return base + turn_len * (k - 1)

    def turn_end(k):
        return base + turn_len * k

    # days off as sets of dates per person
    off = {p: set() for p in people}
    for d in data.get("days_off", []):
        off[d["person"]].add(date.fromisoformat(d["date"]))

    def free(person, k):
        s = turn_start(k)
        e = turn_end(k)
        d = s.date()
        last = (e - timedelta(minutes=1)).date()
        while d <= last:
            if d in off[person]:
                return False
            d += timedelta(days=1)
        return True

    # Planning
    queue = list(people)
    assign = [None] * (turns + 1)  # index 1..turns
    for k in range(1, turns + 1):
        prev = assign[k - 1] if k > 1 else None
        chosen = None
        for idx, p in enumerate(queue):
            if p == prev:
                continue
            if free(p, k):
                chosen = idx
                break
        if chosen is not None:
            p = queue.pop(chosen)
            queue.append(p)
            assign[k] = p
        else:
            assign[k] = None

    # Swaps
    def is_free_for(person, k):
        if person is None:
            return True
        return free(person, k)

    for a, b in data.get("swaps", []):
        pa, pb = assign[a], assign[b]
        # exchange; void if someone gets a turn they are not free for
        new_a, new_b = pb, pa
        if (new_a is not None and not free(new_a, a)) or (new_b is not None and not free(new_b, b)):
            continue
        assign[a], assign[b] = new_a, new_b

    # Build timeline of base on-call per turn
    rep_s = datetime.fromisoformat(data["report"]["start"])
    rep_e = datetime.fromisoformat(data["report"]["end"])

    # Cover segments: compute per-minute? Use boundary-based approach.
    covers = data.get("covers", [])
    cover_list = []
    for i, c in enumerate(covers):
        cover_list.append((datetime.fromisoformat(c["start"]),
                           datetime.fromisoformat(c["end"]),
                           c["person"], i))

    # Collect all boundary points within report
    points_set = {rep_s, rep_e}
    for k in range(1, turns + 1):
        for t in (turn_start(k), turn_end(k)):
            if rep_s < t < rep_e:
                points_set.add(t)
    for s, e, _, _ in cover_list:
        for t in (s, e):
            if rep_s < t < rep_e:
                points_set.add(t)
    pts = sorted(points_set)

    def turn_at(t):
        # turn k with turn_start(k) <= t < turn_end(k)
        delta = t - base
        if delta < timedelta(0):
            return None
        secs = int(delta.total_seconds())
        per = int(turn_len.total_seconds())
        k = secs // per + 1
        if 1 <= k <= turns:
            return k
        return None

    def on_call_at(t):
        # covers: later in list holds
        best = None
        for s, e, p, i in cover_list:
            if s <= t < e:
                if best is None or i > best[1]:
                    best = (p, i)
        if best is not None:
            return best[0]
        k = turn_at(t)
        if k is None:
            return None
        return assign[k]

    # Segments between consecutive boundary points
    segs = []
    for i in range(len(pts) - 1):
        s, e = pts[i], pts[i + 1]
        p = on_call_at(s)
        if segs and segs[-1][2] == p and segs[-1][1] == s:
            segs[-1][1] = e
        else:
            segs.append([s, e, p])

    # Points: hour-weighted, weekend double, ceil per stretch
    def weighted_minutes(s, e):
        total = 0  # in minutes, weekend doubled
        t = s
        while t < e:
            nxt_day = datetime(t.year, t.month, t.day) + timedelta(days=1)
            seg_end = min(nxt_day, e)
            mins = int((seg_end - t).total_seconds() // 60)
            mult = 2 if t.weekday() >= 5 else 1
            total += mins * mult
            t = seg_end
        return total

    person_points = {p: 0 for p in people}
    for s, e, p in segs:
        if p is None:
            continue
        wm = weighted_minutes(s, e)
        pts_h = -(-wm // 60)  # ceil of wm/60
        person_points[p] += pts_h

    stretches = [
        {"start": s.strftime("%Y-%m-%dT%H:%M"),
         "end": e.strftime("%Y-%m-%dT%H:%M"),
         "person": p}
        for s, e, p in segs
    ]

    order = {p: i for i, p in enumerate(people)}
    points = sorted(
        [{"person": p, "points": person_points[p]} for p in people],
        key=lambda x: (-x["points"], order[x["person"]]),
    )

    return {"stretches": stretches, "points": points}
