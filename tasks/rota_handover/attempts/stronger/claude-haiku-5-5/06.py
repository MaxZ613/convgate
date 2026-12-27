from datetime import datetime, date, timedelta

def solve(data):
    people = list(data["people"])
    first_day = date.fromisoformat(data["first_day"])
    hh, mm = map(int, data["handover"].split(":"))
    turn_days = data["turn_days"]
    turns = data["turns"]
    turn_start0 = datetime(first_day.year, first_day.month, first_day.day, hh, mm)
    turn_len = timedelta(days=turn_days)

    # days off as set of (person, date)
    off = set()
    for d in data.get("days_off", []):
        off.add((d["person"], date.fromisoformat(d["date"])))

    def pt(s):
        return datetime.strptime(s, "%Y-%m-%dT%H:%M")

    def free(person, t):
        # check whether any part of turn t (1-indexed) falls on a day off of person
        s = turn_start0 + turn_len * (t - 1)
        e = s + turn_len
        d = s.date()
        last = (e - timedelta(minutes=1)).date()
        while d <= last:
            if (person, d) in off:
                return False
            d += timedelta(days=1)
        return True

    # planning
    assign = [None] * (turns + 1)  # 1-indexed
    queue = list(people)
    for t in range(1, turns + 1):
        chosen = None
        for idx, p in enumerate(queue):
            if not free(p, t):
                continue
            if t > 1 and assign[t - 1] == p:
                continue
            chosen = idx
            break
        if chosen is None:
            assign[t] = None
        else:
            p = queue.pop(chosen)
            assign[t] = p
            queue.append(p)

    # swaps
    for a, b in data.get("swaps", []):
        pa, pb = assign[a], assign[b]
        # new assignment: a gets pb, b gets pa
        ok = True
        if pb is not None and not free(pb, a):
            ok = False
        if pa is not None and not free(pa, b):
            ok = False
        if ok:
            assign[a], assign[b] = pb, pa

    rep_start = pt(data["report"]["start"])
    rep_end = pt(data["report"]["end"])

    # build segments: list of (start, end, person) over the whole rota, then covers
    rota_end = turn_start0 + turn_len * turns
    # boundaries
    bounds = {rep_start, rep_end}
    for t in range(1, turns + 1):
        s = turn_start0 + turn_len * (t - 1)
        bounds.add(s)
    bounds.add(rota_end)
    covers = []
    for c in data.get("covers", []):
        cs, ce = pt(c["start"]), pt(c["end"])
        covers.append((cs, ce, c["person"]))
        bounds.add(cs)
        bounds.add(ce)
    pts_sorted = sorted(b for b in bounds if rep_start <= b <= rep_end)

    def turn_of(t_time):
        if t_time < turn_start0 or t_time >= rota_end:
            return None
        delta = t_time - turn_start0
        idx = int(delta // turn_len) + 1
        return idx

    def person_at(t_time):
        # covers: later ones hold
        for cs, ce, p in reversed(covers):
            if cs <= t_time < ce:
                return p
        idx = turn_of(t_time)
        if idx is None:
            return None
        return assign[idx]

    # elementary intervals
    pieces = []
    for i in range(len(pts_sorted) - 1):
        s, e = pts_sorted[i], pts_sorted[i + 1]
        if s >= e:
            continue
        pieces.append((s, e, person_at(s)))

    # merge into stretches
    stretches = []
    for s, e, p in pieces:
        if stretches and stretches[-1][2] == p:
            stretches[-1][1] = e
        else:
            stretches.append([s, e, p])

    # points
    points = {p: 0 for p in people}
    import math
    from fractions import Fraction
    for s, e, p in stretches:
        if p is None:
            continue
        # weighted hours: weekend minutes count double
        total_min = 0
        cur = s
        while cur < e:
            nxt_day = datetime(cur.year, cur.month, cur.day) + timedelta(days=1)
            seg_end = min(nxt_day, e)
            mins = int((seg_end - cur).total_seconds() // 60)
            w = 2 if cur.weekday() >= 5 else 1
            total_min += mins * w
            cur = seg_end
        # points = ceil(weighted hours)
        hours_num = total_min  # in minutes; hours = total_min/60
        pts_val = -(-hours_num // 60)
        points[p] += pts_val

    out_stretches = []
    for s, e, p in stretches:
        out_stretches.append({
            "start": s.strftime("%Y-%m-%dT%H:%M"),
            "end": e.strftime("%Y-%m-%dT%H:%M"),
            "person": p,
        })

    order = {p: i for i, p in enumerate(people)}
    pts_list = sorted(people, key=lambda p: (-points[p], order[p]))
    out_points = [{"person": p, "points": int(points[p])} for p in pts_list]

    return {"stretches": out_stretches, "points": out_points}
