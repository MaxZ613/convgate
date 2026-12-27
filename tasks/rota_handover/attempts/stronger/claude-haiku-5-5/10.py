from datetime import datetime, timedelta, date


def solve(data):
    people = list(data["people"])
    first_day = date.fromisoformat(data["first_day"])
    hh, mm = map(int, data["handover"].split(":"))
    turn_days = int(data["turn_days"])
    turns = int(data["turns"])

    base = datetime(first_day.year, first_day.month, first_day.day, hh, mm)
    turn_len = timedelta(days=turn_days)

    # Turn intervals (1-indexed list via index 0 unused)
    t_start = [None] * (turns + 1)
    t_end = [None] * (turns + 1)
    for k in range(1, turns + 1):
        t_start[k] = base + turn_len * (k - 1)
        t_end[k] = base + turn_len * k

    # Days off per person
    off = {p: set() for p in people}
    for d in data.get("days_off", []):
        off.setdefault(d["person"], set()).add(date.fromisoformat(d["date"]))

    def free(person, k):
        if person not in off:
            return True
        s, e = t_start[k], t_end[k]
        day = s.date()
        last = (e - timedelta(minutes=1)).date() if e > s else day
        cur = day
        while cur <= last:
            if cur in off[person]:
                return False
            cur += timedelta(days=1)
        return True

    # Planning with queue
    queue = list(people)
    assign = [None] * (turns + 1)  # person or None
    for k in range(1, turns + 1):
        prev = assign[k - 1] if k > 1 else None
        chosen_idx = None
        for i, p in enumerate(queue):
            if p == prev:
                continue
            if free(p, k):
                chosen_idx = i
                break
        if chosen_idx is None:
            assign[k] = None
        else:
            p = queue.pop(chosen_idx)
            queue.append(p)
            assign[k] = p

    # Swaps
    for a, b in data.get("swaps", []):
        pa, pb = assign[a], assign[b]
        if pa is None and pb is None:
            continue
        # new holder of a is pb, of b is pa
        ok = True
        if pb is not None and not free(pb, a):
            ok = False
        if pa is not None and not free(pa, b):
            ok = False
        if ok:
            assign[a], assign[b] = pb, pa

    # Build base timeline of holders as segments: (start, end, person)
    segs = []
    for k in range(1, turns + 1):
        segs.append((t_start[k], t_end[k], assign[k]))

    covers = data.get("covers", [])
    cov = []
    for c in covers:
        cov.append((datetime.fromisoformat(c["start"]), datetime.fromisoformat(c["end"]), c["person"]))

    rs = datetime.fromisoformat(data["report"]["start"])
    re_ = datetime.fromisoformat(data["report"]["end"])

    # Collect breakpoints
    pts = {rs, re_}
    for s, e, _ in segs:
        pts.add(s)
        pts.add(e)
    for s, e, _ in cov:
        pts.add(s)
        pts.add(e)
    pts = sorted(x for x in pts if rs <= x <= re_)

    def holder_at(t):
        # cover: later in list wins
        res = None
        found = False
        for s, e, p in cov:
            if s <= t < e:
                res = p
                found = True
        if found:
            return res
        for s, e, p in segs:
            if s <= t < e:
                return p
        return None

    # Piecewise intervals with their holder
    pieces = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        if a >= b:
            continue
        pieces.append((a, b, holder_at(a)))

    # Merge consecutive same-person pieces
    stretches = []
    for a, b, p in pieces:
        if stretches and stretches[-1][2] == p:
            stretches[-1][1] = b
        else:
            stretches.append([a, b, p])

    def weighted_hours(a, b):
        total = 0.0
        cur = a
        while cur < b:
            nxt_day = datetime(cur.year, cur.month, cur.day) + timedelta(days=1)
            seg_end = min(b, nxt_day)
            mins = (seg_end - cur).total_seconds() / 60.0
            mult = 2 if cur.weekday() >= 5 else 1
            total += mins * mult / 60.0
            cur = seg_end
        return total

    score = {p: 0 for p in people}
    import math
    for a, b, p in stretches:
        if p is None:
            continue
        pts_val = math.ceil(round(weighted_hours(a, b), 9))
        score[p] = score.get(p, 0) + pts_val

    def fmt(t):
        return t.strftime("%Y-%m-%dT%H:%M")

    out_st = [{"start": fmt(a), "end": fmt(b), "person": p} for a, b, p in stretches]
    order = {p: i for i, p in enumerate(people)}
    ranked = sorted(people, key=lambda p: (-score.get(p, 0), order[p]))
    out_pts = [{"person": p, "points": int(score.get(p, 0))} for p in ranked]

    return {"stretches": out_st, "points": out_pts}
