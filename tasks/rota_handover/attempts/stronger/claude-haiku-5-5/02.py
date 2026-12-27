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

    # Turn i (1-based) interval
    turn_start = {}
    turn_end = {}
    for i in range(1, turns + 1):
        s = base + turn_len * (i - 1)
        turn_start[i] = s
        turn_end[i] = s + turn_len

    days_off = {p: set() for p in people}
    for d in data.get("days_off", []):
        days_off.setdefault(d["person"], set()).add(date.fromisoformat(d["date"]))

    def free_for(person, i):
        # no day off overlapping [turn_start, turn_end)
        s = turn_start[i]
        e = turn_end[i]
        dset = days_off.get(person, set())
        if not dset:
            return True
        # iterate days covering [s, e)
        d = s.date()
        last = (e - timedelta(minutes=1)).date()
        while d <= last:
            if d in dset:
                return False
            d += timedelta(days=1)
        return True

    # Planning
    assignment = {}
    queue = list(people)
    for i in range(1, turns + 1):
        prev = assignment.get(i - 1)
        chosen = None
        for idx, p in enumerate(queue):
            if free_for(p, i) and p != prev:
                chosen = idx
                break
        if chosen is None:
            assignment[i] = None
        else:
            p = queue.pop(chosen)
            queue.append(p)
            assignment[i] = p

    # Swaps
    for a, b in data.get("swaps", []):
        pa = assignment.get(a)
        pb = assignment.get(b)
        # Candidate after swap
        new_a = pb
        new_b = pa
        ok = True
        if new_a is not None and not free_for(new_a, a):
            ok = False
        if new_b is not None and not free_for(new_b, b):
            ok = False
        if ok:
            assignment[a] = new_a
            assignment[b] = new_b

    covers = []
    for c in data.get("covers", []):
        covers.append((_parse_dt(c["start"]), _parse_dt(c["end"]), c["person"]))

    report_start = _parse_dt(data["report"]["start"])
    report_end = _parse_dt(data["report"]["end"])

    # Build breakpoints
    points_set = {report_start, report_end}
    for i in range(1, turns + 1):
        for t in (turn_start[i], turn_end[i]):
            if report_start < t < report_end:
                points_set.add(t)
    for cs, ce, _ in covers:
        for t in (cs, ce):
            if report_start < t < report_end:
                points_set.add(t)
    pts = sorted(points_set)

    def turn_at(t):
        # turn index whose interval contains t, or None
        if t < base:
            return None
        delta = t - base
        idx = int(delta // turn_len) + 1
        if 1 <= idx <= turns:
            return idx
        return None

    def on_call_at(t):
        # covers: later wins
        for cs, ce, p in reversed(covers):
            if cs <= t < ce:
                return p
        i = turn_at(t)
        if i is None:
            return None
        return assignment.get(i)

    # Build segments with a person each
    segments = []  # [start, end, person]
    for k in range(len(pts) - 1):
        s, e = pts[k], pts[k + 1]
        person = on_call_at(s)
        if segments and segments[-1][2] == person and segments[-1][1] == s:
            segments[-1][1] = e
        else:
            segments.append([s, e, person])

    # Merge consecutive same-person segments (already handled above)
    stretches = []
    for s, e, p in segments:
        stretches.append({"start": _fmt_dt(s), "end": _fmt_dt(e), "person": p})

    # Points
    point_totals = {p: 0 for p in people}
    for s, e, p in segments:
        if p is None:
            continue
        # compute weighted hours: each minute weight 2 if weekend else 1
        total_min = 0
        cur = s
        while cur < e:
            day_end = datetime(cur.year, cur.month, cur.day) + timedelta(days=1)
            seg_end = min(day_end, e)
            minutes = int((seg_end - cur).total_seconds() // 60)
            weight = 2 if cur.weekday() >= 5 else 1
            total_min += minutes * weight
            cur = seg_end
        # hours weighted, rounded up
        hours_num = total_min  # in minutes; hours = total_min/60
        pts_val = -(-hours_num // 60)
        point_totals[p] = point_totals.get(p, 0) + pts_val

    order = {p: idx for idx, p in enumerate(people)}
    points_list = sorted(
        [{"person": p, "points": int(point_totals.get(p, 0))} for p in people],
        key=lambda x: (-x["points"], order[x["person"]]),
    )

    return {"stretches": stretches, "points": points_list}
