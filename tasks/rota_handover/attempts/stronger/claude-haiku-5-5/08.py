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
    turn_start = [base + i * turn_len for i in range(turns)]
    turn_end = [s + turn_len for s in turn_start]

    # days off per person
    off = {p: set() for p in people}
    for d in data.get("days_off", []):
        off[d["person"]].add(date.fromisoformat(d["date"]))

    def free_for(person, idx):
        if person is None:
            return False
        s, e = turn_start[idx], turn_end[idx]
        if person not in off:
            return True
        day = s.date()
        last = (e - timedelta(minutes=1)).date() if e > s else day
        cur = day
        while cur <= last:
            if cur in off[person]:
                return False
            cur += timedelta(days=1)
        return True

    # planning
    queue = list(people)
    assign = [None] * turns
    for i in range(turns):
        prev = assign[i - 1] if i > 0 else None
        chosen = None
        for p in queue:
            if free_for(p, i) and p != prev:
                chosen = p
                break
        if chosen is not None:
            assign[i] = chosen
            queue.remove(chosen)
            queue.append(chosen)

    # swaps
    for a, b in data.get("swaps", []):
        ia, ib = a - 1, b - 1
        pa, pb = assign[ia], assign[ib]
        ok_a = pb is None or free_for(pb, ia)
        ok_b = pa is None or free_for(pa, ib)
        if not (ok_a and ok_b):
            continue
        assign[ia], assign[ib] = pb, pa

    # build timeline of base on-call person over the rota
    rep_s = _parse_dt(data["report"]["start"])
    rep_e = _parse_dt(data["report"]["end"])

    covers = []
    for c in data.get("covers", []):
        covers.append((_parse_dt(c["start"]), _parse_dt(c["end"]), c["person"]))

    # breakpoints
    points_set = {rep_s, rep_e}
    for s in turn_start:
        points_set.add(s)
    for e in turn_end:
        points_set.add(e)
    for cs, ce, _ in covers:
        points_set.add(cs)
        points_set.add(ce)
    pts = sorted(t for t in points_set if rep_s <= t <= rep_e)

    def on_call_at_segment(t0):
        # returns person for the minute starting at t0
        for cs, ce, p in reversed(covers):
            if cs <= t0 < ce:
                return p
        # turn
        for i in range(turns):
            if turn_start[i] <= t0 < turn_end[i]:
                return assign[i]
        return None

    segments = []
    for k in range(len(pts) - 1):
        a, b = pts[k], pts[k + 1]
        if a >= b:
            continue
        p = on_call_at_segment(a)
        if segments and segments[-1][2] == p and segments[-1][1] == a:
            segments[-1] = (segments[-1][0], b, p)
        else:
            segments.append((a, b, p))

    # merge consecutive same-person
    merged = []
    for s, e, p in segments:
        if merged and merged[-1][2] == p and merged[-1][1] == s:
            merged[-1] = (merged[-1][0], e, p)
        else:
            merged.append((s, e, p))

    # points
    pts_total = {p: 0 for p in people}
    for s, e, p in merged:
        if p is None:
            continue
        total = 0.0
        cur = s
        while cur < e:
            nxt_day = datetime(cur.year, cur.month, cur.day) + timedelta(days=1)
            seg_end = min(nxt_day, e)
            minutes = (seg_end - cur).total_seconds() / 60.0
            weight = 2 if cur.weekday() >= 5 else 1
            total += minutes * weight
            cur = seg_end
        hours_points = total / 60.0
        import math
        pts_total[p] += math.ceil(round(hours_points, 9))

    stretches = [
        {"start": _fmt_dt(s), "end": _fmt_dt(e), "person": p}
        for s, e, p in merged
    ]
    order = {p: i for i, p in enumerate(people)}
    points = sorted(
        ({"person": p, "points": pts_total[p]} for p in people),
        key=lambda x: (-x["points"], order[x["person"]]),
    )
    return {"stretches": stretches, "points": points}
