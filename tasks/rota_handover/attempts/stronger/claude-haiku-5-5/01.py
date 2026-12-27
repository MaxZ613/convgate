from datetime import datetime, date, timedelta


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
    base = datetime(first_day.year, first_day.month, first_day.day, hh, mm)
    turn_len = timedelta(days=turn_days)

    # days off: person -> set of dates
    off = {p: set() for p in people}
    for d in data.get("days_off", []):
        off.setdefault(d["person"], set()).add(date.fromisoformat(d["date"]))

    # turn intervals
    tstart = [None] * (turns + 1)
    tend = [None] * (turns + 1)
    for t in range(1, turns + 1):
        tstart[t] = base + turn_len * (t - 1)
        tend[t] = tstart[t] + turn_len

    def free_for(person, t):
        if person not in off:
            return True
        # check every calendar date overlapping [tstart, tend)
        s = tstart[t]
        e = tend[t]
        d = s.date()
        last = (e - timedelta(minutes=1)).date()
        while d <= last:
            if d in off[person]:
                return False
            d += timedelta(days=1)
        return True

    # planning
    assign = [None] * (turns + 1)  # person or None
    queue = list(people)
    for t in range(1, turns + 1):
        prev = assign[t - 1] if t > 1 else None
        chosen = None
        for idx, p in enumerate(queue):
            if p == prev:
                continue
            if not free_for(p, t):
                continue
            chosen = idx
            break
        if chosen is not None:
            p = queue.pop(chosen)
            queue.append(p)
            assign[t] = p
        else:
            assign[t] = None

    # swaps
    for a, b in data.get("swaps", []):
        pa, pb = assign[a], assign[b]
        # new holder of a is pb, new holder of b is pa
        ok = True
        if pb is not None and not free_for(pb, a):
            ok = False
        if pa is not None and not free_for(pa, b):
            ok = False
        if ok:
            assign[a], assign[b] = pb, pa

    # build base segments: list of (start, end, person) covering rota
    segs = []
    for t in range(1, turns + 1):
        segs.append([tstart[t], tend[t], assign[t]])

    # covers: per minute resolution would be heavy; use boundary-based sweep
    covers = []
    for i, c in enumerate(data.get("covers", [])):
        covers.append((_parse_dt(c["start"]), _parse_dt(c["end"]), c["person"], i))

    # collect boundaries
    bounds = set()
    for s, e, _ in segs:
        bounds.add(s)
        bounds.add(e)
    for cs, ce, _, _ in covers:
        bounds.add(cs)
        bounds.add(ce)
    rs = _parse_dt(data["report"]["start"])
    re_ = _parse_dt(data["report"]["end"])
    bounds.add(rs)
    bounds.add(re_)
    bl = sorted(b for b in bounds if rs <= b <= re_)

    # for each elementary interval determine who is on call
    def holder_at(moment):
        for s, e, p in segs:
            if s <= moment < e:
                base_p = p
                break
        else:
            base_p = None
        best = None
        for cs, ce, cp, ci in covers:
            if cs <= moment < ce:
                if best is None or ci > best[0]:
                    best = (ci, cp)
        if best is not None:
            return best[1]
        return base_p

    pieces = []
    for i in range(len(bl) - 1):
        s, e = bl[i], bl[i + 1]
        if s >= e:
            continue
        pieces.append((s, e, holder_at(s)))

    # merge consecutive same person
    stretches = []
    for s, e, p in pieces:
        if stretches and stretches[-1][2] == p and stretches[-1][1] == s:
            stretches[-1][1] = e
        else:
            stretches.append([s, e, p])

    # points
    pts = {p: 0 for p in people}
    out_st = []
    for s, e, p in stretches:
        out_st.append({"start": _fmt_dt(s), "end": _fmt_dt(e), "person": p})
        if p is None:
            continue
        # count hours, weekends doubled, per hour resolution
        total = 0.0
        cur = s
        while cur < e:
            nxt = min(e, cur + timedelta(hours=1)) if False else None
            # compute within this day
            day_end = datetime(cur.year, cur.month, cur.day) + timedelta(days=1)
            seg_end = min(e, day_end)
            secs = (seg_end - cur).total_seconds()
            mult = 2 if cur.weekday() >= 5 else 1
            total += (secs / 3600.0) * mult
            cur = seg_end
        import math
        pts[p] = pts.get(p, 0) + int(math.ceil(total - 1e-9))

    order = {p: i for i, p in enumerate(people)}
    plist = [{"person": p, "points": pts.get(p, 0)} for p in people]
    plist.sort(key=lambda x: (-x["points"], order[x["person"]]))

    return {"stretches": out_st, "points": plist}
