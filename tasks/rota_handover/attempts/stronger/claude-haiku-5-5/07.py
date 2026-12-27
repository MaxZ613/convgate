from datetime import datetime, timedelta, date

def solve(data):
    people = list(data["people"])
    first_day = date.fromisoformat(data["first_day"])
    hh, mm = map(int, data["handover"].split(":"))
    turn_days = data["turn_days"]
    turns = data["turns"]
    turn_len = timedelta(days=turn_days)
    start0 = datetime(first_day.year, first_day.month, first_day.day, hh, mm)

    # turn intervals (1-based index -> (start, end))
    tstart = {}
    tend = {}
    for i in range(1, turns + 1):
        s = start0 + turn_len * (i - 1)
        tstart[i] = s
        tend[i] = s + turn_len

    off = {p: set() for p in people}
    for d in data.get("days_off", []):
        off[d["person"]].add(date.fromisoformat(d["date"]))

    def free(person, i):
        s, e = tstart[i], tend[i]
        d = s.date()
        last = (e - timedelta(microseconds=1)).date()
        while d <= last:
            if d in off[person]:
                return False
            d += timedelta(days=1)
        return True

    # planning
    queue = list(people)
    assign = {}  # turn -> person or None
    for i in range(1, turns + 1):
        prev = assign.get(i - 1)
        chosen = None
        for idx, p in enumerate(queue):
            if p == prev:
                continue
            if not free(p, i):
                continue
            chosen = p
            queue.pop(idx)
            queue.append(p)
            break
        assign[i] = chosen

    # swaps
    for a, b in data.get("swaps", []):
        pa, pb = assign.get(a), assign.get(b)
        # new assignment
        na, nb = pb, pa
        ok = True
        if na is not None and not free(na, a):
            ok = False
        if nb is not None and not free(nb, b):
            ok = False
        if ok:
            assign[a], assign[b] = na, nb

    # covers: list of (start, end, person); later overrides earlier
    covers = [(datetime.fromisoformat(c["start"]), datetime.fromisoformat(c["end"]), c["person"])
              for c in data.get("covers", [])]

    rs = datetime.fromisoformat(data["report"]["start"])
    re_ = datetime.fromisoformat(data["report"]["end"])

    # breakpoints
    pts = {rs, re_}
    for i in range(1, turns + 1):
        for t in (tstart[i], tend[i]):
            if rs < t < re_:
                pts.add(t)
    for s, e, _ in covers:
        for t in (s, e):
            if rs < t < re_:
                pts.add(t)
    pts = sorted(pts)

    def turn_at(t):
        if t < start0:
            return None
        k = int((t - start0) // turn_len) + 1
        if k > turns:
            return None
        return k

    def who(t):
        # cover: latest covering entry containing t
        res = None
        found = False
        for idx, (s, e, p) in enumerate(covers):
            if s <= t < e:
                res = p
                found = True
        if found:
            return res
        k = turn_at(t)
        if k is None:
            return None
        return assign.get(k)

    # build segments between breakpoints
    segs = []
    for j in range(len(pts) - 1):
        a, b = pts[j], pts[j + 1]
        p = who(a)
        if segs and segs[-1][2] == p:
            segs[-1][1] = b
        else:
            segs.append([a, b, p])

    stretches = []
    points = {p: 0 for p in people}
    for a, b, p in segs:
        stretches.append({"start": a.strftime("%Y-%m-%dT%H:%M"),
                          "end": b.strftime("%Y-%m-%dT%H:%M"),
                          "person": p})
        if p is not None:
            # hours with weekend double counting, per day slice
            total = 0.0
            cur = a
            while cur < b:
                nxt_day = datetime(cur.year, cur.month, cur.day) + timedelta(days=1)
                seg_end = min(nxt_day, b)
                hrs = (seg_end - cur).total_seconds() / 3600.0
                mult = 2 if cur.weekday() >= 5 else 1
                total += hrs * mult
                cur = seg_end
            import math
            points[p] += math.ceil(total - 1e-9)

    order = {p: i for i, p in enumerate(people)}
    pl = sorted(people, key=lambda p: (-points[p], order[p]))
    return {"stretches": stretches,
            "points": [{"person": p, "points": points[p]} for p in pl]}
