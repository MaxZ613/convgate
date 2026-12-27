from datetime import datetime, timedelta

def solve(data):
    people = data["people"]
    first_day = datetime.strptime(data["first_day"], "%Y-%m-%d")
    hh, mm = map(int, data["handover"].split(":"))
    first_start = first_day + timedelta(hours=hh, minutes=mm)
    turn_days = data["turn_days"]
    turns_n = data["turns"]
    turn_len = timedelta(days=turn_days)

    days_off = data["days_off"]
    # map person -> set of date objects
    off_map = {}
    for d in days_off:
        p = d["person"]
        dt = datetime.strptime(d["date"], "%Y-%m-%d").date()
        off_map.setdefault(p, set()).add(dt)

    # turn boundaries
    turn_starts = [first_start + i*turn_len for i in range(turns_n)]
    turn_ends = [s + turn_len for s in turn_starts]

    def is_free(person, start, end):
        offs = off_map.get(person)
        if not offs:
            return True
        # check each date in [start.date(), end.date()] roughly
        d = start.date()
        end_date = end.date()
        # iterate days covering the turn's date range
        cur = d
        while cur <= end_date:
            day_start = datetime(cur.year, cur.month, cur.day)
            day_end = day_start + timedelta(days=1)
            # does turn overlap this day?
            if cur in offs:
                if start < day_end and day_start < end:
                    return False
            cur += timedelta(days=1)
        return True

    queue = list(people)
    assigned = [None] * turns_n  # person or None (vacant)
    prev_person = None

    for i in range(turns_n):
        s, e = turn_starts[i], turn_ends[i]
        chosen = None
        chosen_idx = None
        for idx, p in enumerate(queue):
            if p == prev_person:
                continue
            if is_free(p, s, e):
                chosen = p
                chosen_idx = idx
                break
        if chosen is not None:
            assigned[i] = chosen
            queue.pop(chosen_idx)
            queue.append(chosen)
            prev_person = chosen
        else:
            assigned[i] = None
            prev_person = None  # turn before next one is vacant, so nobody "had" it

    # Apply swaps
    swaps = data["swaps"]
    for a, b in swaps:
        ia = a - 1
        ib = b - 1
        pa = assigned[ia]
        pb = assigned[ib]
        # check validity
        valid = True
        if pb is not None:
            if not is_free(pb, turn_starts[ia], turn_ends[ia]):
                valid = False
        if pa is not None:
            if not is_free(pa, turn_starts[ib], turn_ends[ib]):
                valid = False
        if valid:
            assigned[ia], assigned[ib] = pb, pa

    # Build timeline of events: list of (start, end, person) for turns
    # We'll build a fine-grained event list using sorted breakpoints approach.
    # Collect all boundary points: turn boundaries + cover boundaries, clipped to [rota_start, rota_end]
    rota_start = turn_starts[0]
    rota_end = turn_ends[-1]

    covers = data["covers"]
    # Build list of cover intervals with order index (later in list wins)
    cover_intervals = []
    for idx, c in enumerate(covers):
        cs = datetime.strptime(c["start"], "%Y-%m-%dT%H:%M")
        ce = datetime.strptime(c["end"], "%Y-%m-%dT%H:%M")
        # clip to rota range (not strictly necessary but safe)
        cover_intervals.append((cs, ce, c["person"], idx))

    # Collect breakpoints
    breakpoints = set()
    breakpoints.add(rota_start)
    breakpoints.add(rota_end)
    for s in turn_starts:
        if rota_start <= s <= rota_end:
            breakpoints.add(s)
    for e in turn_ends:
        if rota_start <= e <= rota_end:
            breakpoints.add(e)
    for cs, ce, p, idx in cover_intervals:
        if rota_start <= cs <= rota_end:
            breakpoints.add(cs)
        if rota_start <= ce <= rota_end:
            breakpoints.add(ce)
        # also clip ones partially overlapping
        if cs < rota_start < ce:
            breakpoints.add(rota_start)
        if cs < rota_end < ce:
            breakpoints.add(rota_end)

    # report boundaries too
    report_start = datetime.strptime(data["report"]["start"], "%Y-%m-%dT%H:%M")
    report_end = datetime.strptime(data["report"]["end"], "%Y-%m-%dT%H:%M")
    breakpoints.add(report_start)
    breakpoints.add(report_end)

    bps = sorted(b for b in breakpoints if report_start <= b <= report_end)
    # ensure boundaries include report_start, report_end
    if not bps or bps[0] != report_start:
        bps = [report_start] + bps
    if bps[-1] != report_end:
        bps = bps + [report_end]
    bps = sorted(set(bps))

    def person_at(t):
        # t is a point in time; find turn that contains it (base assignment)
        # find which turn index covers t (t in [turn_starts[i], turn_ends[i]))
        base = None
        # binary search could be used but turns_n <= 60, fine linear
        for i in range(turns_n):
            if turn_starts[i] <= t < turn_ends[i]:
                base = assigned[i]
                break
        # apply covers: later index wins among those covering t
        result = base
        best_idx = -1
        for cs, ce, p, idx in cover_intervals:
            if cs <= t < ce:
                if idx > best_idx:
                    best_idx = idx
                    result = p
        return result

    # Build segments between consecutive breakpoints
    segments = []
    for i in range(len(bps) - 1):
        s, e = bps[i], bps[i+1]
        if s >= e:
            continue
        mid = s + (e - s) / 2
        p = person_at(mid)
        segments.append((s, e, p))

    # Merge consecutive segments with same person
    stretches = []
    for s, e, p in segments:
        if stretches and stretches[-1][2] == p:
            stretches[-1] = (stretches[-1][0], e, p)
        else:
            stretches.append((s, e, p))

    # Compute points
    points = {p: 0 for p in people}

    def hours_weighted(s, e):
        # split by calendar day, count hours (weekend doubled), return float hours
        total = 0.0
        cur = s
        while cur < e:
            day_start = datetime(cur.year, cur.month, cur.day)
            next_day = day_start + timedelta(days=1)
            seg_end = min(e, next_day)
            dur = (seg_end - cur).total_seconds() / 3600.0
            weekday = cur.weekday()  # Monday=0 ... Sunday=6
            if weekday in (5, 6):
                dur *= 2
            total += dur
            cur = seg_end
        return total

    import math
    for s, e, p in stretches:
        if p is None:
            continue
        hrs = hours_weighted(s, e)
        pts = math.ceil(hrs - 1e-9)  # round up, guard float error
        points[p] += pts

    # Build output
    out_stretches = []
    for s, e, p in stretches:
        out_stretches.append({
            "start": s.strftime("%Y-%m-%dT%H:%M"),
            "end": e.strftime("%Y-%m-%dT%H:%M"),
            "person": p
        })

    # points sorted by points desc, then by people order
    person_order = {p: i for i, p in enumerate(people)}
    points_list = [{"person": p, "points": points[p]} for p in people]
    points_list.sort(key=lambda x: (-x["points"], person_order[x["person"]]))

    return {"stretches": out_stretches, "points": points_list}
