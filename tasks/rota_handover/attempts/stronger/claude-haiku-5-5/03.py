from datetime import datetime, timedelta, date

def solve(data):
    people = list(data["people"])
    first_day = date.fromisoformat(data["first_day"])
    hh, mm = map(int, data["handover"].split(":"))
    turn_days = int(data["turn_days"])
    turns = int(data["turns"])

    start0 = datetime(first_day.year, first_day.month, first_day.day, hh, mm)
    turn_len = timedelta(days=turn_days)

    # Days off per person, as set of dates
    off = {p: set() for p in people}
    for d in data.get("days_off", []):
        off[d["person"]].add(date.fromisoformat(d["date"]))

    def turn_bounds(t):  # t is 1-based
        s = start0 + turn_len * (t - 1)
        return s, s + turn_len

    def free(person, t):
        s, e = turn_bounds(t)
        # days touched by [s, e)
        d = s.date()
        last = (e - timedelta(minutes=1)).date()
        while d <= last:
            if d in off[person]:
                return False
            d += timedelta(days=1)
        return True

    # Planning
    assign = {}  # turn -> person or None
    queue = list(people)
    for t in range(1, turns + 1):
        chosen = None
        for idx, p in enumerate(queue):
            if not free(p, t):
                continue
            if t > 1 and assign.get(t - 1) == p:
                continue
            chosen = idx
            break
        if chosen is None:
            assign[t] = None
        else:
            p = queue.pop(chosen)
            queue.append(p)
            assign[t] = p

    # Swaps
    for a, b in data.get("swaps", []):
        pa, pb = assign.get(a), assign.get(b)
        # Candidate after swap
        new_a, new_b = pb, pa
        ok = True
        if new_a is not None and not free(new_a, a):
            ok = False
        if ok and new_b is not None and not free(new_b, b):
            ok = False
        if ok:
            assign[a], assign[b] = new_a, new_b

    # Build timeline of base assignment as segments
    bps = set()
    for t in range(1, turns + 1):
        s, e = turn_bounds(t)
        bps.add(s)
        bps.add(e)

    covers = data.get("covers", [])
    for c in covers:
        bps.add(datetime.fromisoformat(c["start"]))
        bps.add(datetime.fromisoformat(c["end"]))

    rep_s = datetime.fromisoformat(data["report"]["start"])
    rep_e = datetime.fromisoformat(data["report"]["end"])
    bps.add(rep_s)
    bps.add(rep_e)

    pts = sorted(p for p in bps if rep_s <= p <= rep_e)

    def turn_at(moment):
        if moment < start0:
            return None
        delta = moment - start0
        t = int(delta // turn_len) + 1
        if t > turns:
            return None
        return t

    def holder(moment):
        # cover check: later covers win
        cov = None
        for c in covers:
            cs = datetime.fromisoformat(c["start"])
            ce = datetime.fromisoformat(c["end"])
            if cs <= moment < ce:
                cov = c["person"]
        if cov is not None:
            return cov
        t = turn_at(moment)
        if t is None:
            return None
        return assign.get(t)

    # Segments
    segs = []
    for i in range(len(pts) - 1):
        s, e = pts[i], pts[i + 1]
        if s >= e:
            continue
        p = holder(s)
        if segs and segs[-1][2] == p and segs[-1][1] == s:
            segs[-1][1] = e
        else:
            segs.append([s, e, p])

    # Merge consecutive same-person
    merged = []
    for s, e, p in segs:
        if merged and merged[-1][2] == p and merged[-1][1] == s:
            merged[-1][1] = e
        else:
            merged.append([s, e, p])

    def points_for(s, e):
        total = 0
        cur = s
        while cur < e:
            nxt = min(e, datetime(cur.year, cur.month, cur.day) + timedelta(days=1))
            minutes = (nxt - cur).total_seconds() / 60
            mult = 2 if cur.weekday() >= 5 else 1
            total += minutes * mult
            cur = nxt
        return total

    earned = {p: 0 for p in people}
    stretches = []
    for s, e, p in merged:
        stretches.append({
            "start": s.strftime("%Y-%m-%dT%H:%M"),
            "end": e.strftime("%Y-%m-%dT%H:%M"),
            "person": p,
        })
        if p is not None:
            hrs_points = points_for(s, e) / 60
            import math
            earned[p] += math.ceil(hrs_points)

    order = {p: i for i, p in enumerate(people)}
    points = sorted(
        [{"person": p, "points": int(earned[p])} for p in people],
        key=lambda x: (-x["points"], order[x["person"]]),
    )

    return {"stretches": stretches, "points": points}
