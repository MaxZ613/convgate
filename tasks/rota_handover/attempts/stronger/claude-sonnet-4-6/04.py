import math
from datetime import datetime, date, timedelta

def solve(data):
    people = data["people"]
    first_day = date.fromisoformat(data["first_day"])
    handover_str = data["handover"]
    handover_h, handover_m = map(int, handover_str.split(":"))
    turn_days = data["turn_days"]
    turns = data["turns"]
    days_off_data = data["days_off"]
    swaps_data = data["swaps"]
    covers_data = data["covers"]
    report_data = data["report"]

    # Turn start times
    turn_start = []
    for i in range(turns):
        d = first_day + timedelta(days=i * turn_days)
        dt = datetime(d.year, d.month, d.day, handover_h, handover_m)
        turn_start.append(dt)
    
    turn_end = []
    for i in range(turns):
        dt = turn_start[i] + timedelta(days=turn_days)
        turn_end.append(dt)

    # Days off: person -> set of dates
    days_off = {}
    for entry in days_off_data:
        p = entry["person"]
        d = date.fromisoformat(entry["date"])
        days_off.setdefault(p, set()).add(d)

    def person_free_for_turn(person, turn_idx):
        # Check if any day off overlaps with the turn
        # Turn runs from turn_start[turn_idx] to turn_end[turn_idx]
        ts = turn_start[turn_idx]
        te = turn_end[turn_idx]
        if person not in days_off:
            return True
        pdays = days_off[person]
        # Enumerate calendar dates that overlap the turn
        # A day off date d covers 00:00 to 24:00 of d
        # Overlap if day_start < te and day_end > ts
        # i.e., d < te.date() (or d == te.date() and te.time() > 00:00... but day covers 00:00-24:00)
        # day_start = datetime(d, 0,0), day_end = datetime(d+1, 0,0)
        # overlap if day_start < te and day_end > ts
        cur = ts.date()
        end_date = te.date()
        while cur <= end_date:
            if cur in pdays:
                day_start = datetime(cur.year, cur.month, cur.day, 0, 0)
                day_end = datetime(cur.year, cur.month, cur.day, 23, 59) + timedelta(minutes=1)
                if day_start < te and day_end > ts:
                    return False
            cur += timedelta(days=1)
        return True

    # Planning
    queue = list(people)
    assignments = [None] * turns  # None = vacant

    for i in range(turns):
        prev_person = assignments[i-1] if i > 0 else None
        placed = False
        for qi, person in enumerate(queue):
            if person == prev_person:
                continue
            if person_free_for_turn(person, i):
                assignments[i] = person
                queue.pop(qi)
                queue.append(person)
                placed = True
                break
        # if nobody can take it, vacant, queue stays

    # Swaps
    for swap in swaps_data:
        a, b = swap[0] - 1, swap[1] - 1  # 0-indexed
        pa, pb = assignments[a], assignments[b]
        # Check if swap is valid: pa must be free for turn b, pb must be free for turn a
        pa_free = (pa is None) or person_free_for_turn(pa, b)
        pb_free = (pb is None) or person_free_for_turn(pb, a)
        if pa_free and pb_free:
            assignments[a], assignments[b] = pb, pa

    # Build timeline of (start, end, person) for each turn
    # Then apply covers
    report_start = datetime.fromisoformat(report_data["start"])
    report_end = datetime.fromisoformat(report_data["end"])

    # Collect all events within report window
    # We'll work with minutes as integers for precision
    def dt_to_min(dt):
        base = datetime(2000, 1, 1)
        delta = dt - base
        return int(delta.total_seconds() // 60)

    def min_to_dt(m):
        base = datetime(2000, 1, 1)
        return base + timedelta(minutes=m)

    rs = dt_to_min(report_start)
    re = dt_to_min(report_end)

    # Build list of (time, person) change points within [rs, re]
    # Collect all breakpoints
    breakpoints = set()
    breakpoints.add(rs)
    breakpoints.add(re)

    for i in range(turns):
        ts = dt_to_min(turn_start[i])
        te = dt_to_min(turn_end[i])
        if ts > rs and ts < re:
            breakpoints.add(ts)
        if te > rs and te < re:
            breakpoints.add(te)

    covers_parsed = []
    for cov in covers_data:
        cp = cov["person"]
        cs = dt_to_min(datetime.fromisoformat(cov["start"]))
        ce = dt_to_min(datetime.fromisoformat(cov["end"]))
        covers_parsed.append((cp, cs, ce))
        if cs > rs and cs < re:
            breakpoints.add(cs)
        if ce > rs and ce < re:
            breakpoints.add(ce)

    sorted_bp = sorted(breakpoints)

    def get_turn_person(t):
        # find which turn minute t falls in
        for i in range(turns):
            ts = dt_to_min(turn_start[i])
            te = dt_to_min(turn_end[i])
            if ts <= t < te:
                return assignments[i]
        return None

    def get_person_at(t):
        # start with turn assignment
        person = get_turn_person(t)
        # apply covers in order, last wins
        for cp, cs, ce in covers_parsed:
            if cs <= t < ce:
                person = cp
        return person

    # Build stretches
    stretches = []
    for idx in range(len(sorted_bp) - 1):
        seg_start = sorted_bp[idx]
        seg_end = sorted_bp[idx + 1]
        if seg_start >= re or seg_end <= rs:
            continue
        t = seg_start  # sample at start of segment
        person = get_person_at(t)
        stretches.append((seg_start, seg_end, person))

    # Merge consecutive same-person stretches
    merged = []
    for seg in stretches:
        if merged and merged[-1][2] == seg[2]:
            merged[-1] = (merged[-1][0], seg[1], seg[2])
        else:
            merged.append(list(seg))

    # Calculate points
    points = {p: 0 for p in people}

    def count_points(start_min, end_min):
        # Count hours, with weekends doubled, then ceil
        # Need to iterate minute by minute? No, do it day by day
        total = 0.0
        cur = start_min
        while cur < end_min:
            dt = min_to_dt(cur)
            # find end of current calendar day at minute resolution
            next_day = datetime(dt.year, dt.month, dt.day) + timedelta(days=1)
            next_day_min = dt_to_min(next_day)
            seg_end_m = min(end_min, next_day_min)
            duration_min = seg_end_m - cur
            weekday = dt.weekday()  # 0=Mon, 5=Sat, 6=Sun
            multiplier = 2 if weekday >= 5 else 1
            total += duration_min * multiplier
            cur = seg_end_m
        # total is in minutes * multiplier, convert to hours
        hours = total / 60.0
        return math.ceil(hours)

    for seg in merged:
        seg_start, seg_end, person = seg
        if person is not None and person in points:
            pts = count_points(seg_start, seg_end)
            points[person] += pts

    # Format output
    out_stretches = []
    for seg in merged:
        seg_start, seg_end, person = seg
        s = min_to_dt(seg_start).strftime("%Y-%m-%dT%H:%M")
        e = min_to_dt(seg_end).strftime("%Y-%m-%dT%H:%M")
        out_stretches.append({"start": s, "end": e, "person": person})

    # Points sorted: most points first, ties by people order
    people_order = {p: i for i, p in enumerate(people)}
    sorted_points = sorted(people, key=lambda p: (-points[p], people_order[p]))
    out_points = [{"person": p, "points": points[p]} for p in sorted_points]

    return {"stretches": out_stretches, "points": out_points}
