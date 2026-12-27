import math
from datetime import datetime, timedelta

def solve(data):
    people = data["people"]
    first_day = data["first_day"]
    handover = data["handover"]
    turn_days = data["turn_days"]
    turns_n = data["turns"]
    days_off = data["days_off"]
    swaps = data["swaps"]
    covers = data["covers"]
    report = data["report"]

    def parse_date(s):
        y, m, d = map(int, s.split("-"))
        return datetime(y, m, d)

    def parse_dt(s):
        return datetime.fromisoformat(s)

    hh, mm = map(int, handover.split(":"))
    start0 = parse_date(first_day) + timedelta(hours=hh, minutes=mm)

    turn_len = timedelta(days=turn_days)
    # turn i (0-indexed) spans [start0 + i*turn_len, start0 + (i+1)*turn_len)
    turn_starts = [start0 + i * turn_len for i in range(turns_n)]
    turn_ends = [start0 + (i + 1) * turn_len for i in range(turns_n)]

    # days off per person: set of dates
    off_map = {}
    for e in days_off:
        p = e["person"]
        d = parse_date(e["date"])
        off_map.setdefault(p, set()).add(d)

    def is_free(person, turn_idx):
        offs = off_map.get(person)
        if not offs:
            return True
        s = turn_starts[turn_idx]
        e = turn_ends[turn_idx]
        # check each day that overlaps [s,e)
        day = datetime(s.year, s.month, s.day)
        while day < e:
            if s < day + timedelta(days=1) and day < e:
                if day in offs:
                    return False
            day += timedelta(days=1)
        return True

    # Planning
    from collections import deque
    queue = deque(people)
    assigned = [None] * turns_n  # person or None (vacant)
    last_person = None  # person who had previous turn

    for t in range(turns_n):
        n = len(queue)
        chosen = None
        chosen_pos = None
        for i in range(n):
            cand = queue[i]
            if cand == last_person:
                continue
            if is_free(cand, t):
                chosen = cand
                chosen_pos = i
                break
        if chosen is not None:
            assigned[t] = chosen
            # move to back
            for _ in range(chosen_pos):
                queue.append(queue.popleft())
            queue.popleft()
            queue.append(chosen)
            last_person = chosen
        else:
            assigned[t] = None
            last_person = None

    # Swaps
    for a, b in swaps:
        ia = a - 1
        ib = b - 1
        pa = assigned[ia]
        pb = assigned[ib]
        # swap: pa goes to ib, pb goes to ia
        # check validity
        valid = True
        if pb is not None:
            if not is_free(pb, ia):
                valid = False
        if pa is not None:
            if not is_free(pa, ib):
                valid = False
        if valid:
            assigned[ia], assigned[ib] = pb, pa

    # Build base timeline: list of (start, end, person) for turns
    base_intervals = []
    for t in range(turns_n):
        base_intervals.append([turn_starts[t], turn_ends[t], assigned[t]])

    # Apply covers: later covers override earlier ones and base, on overlapping periods
    # We'll build a sorted list of boundary points, then determine owner per segment
    # Collect all boundaries
    boundaries = set()
    for s, e, p in base_intervals:
        boundaries.add(s)
        boundaries.add(e)
    cover_list = []
    for c in covers:
        cs = parse_dt(c["start"])
        ce = parse_dt(c["end"])
        cover_list.append((cs, ce, c["person"]))
        boundaries.add(cs)
        boundaries.add(ce)

    report_start = parse_dt(report["start"])
    report_end = parse_dt(report["end"])
    boundaries.add(report_start)
    boundaries.add(report_end)

    # Filter boundaries to within report range for efficiency, but need boundaries overall
    bl = sorted(b for b in boundaries if report_start <= b <= report_end)
    if not bl or bl[0] != report_start:
        bl = [report_start] + bl
    if bl[-1] != report_end:
        bl = bl + [report_end]
    bl = sorted(set(bl))

    # For each segment [bl[i], bl[i+1]), determine base person then apply covers
    def base_person_at(t):
        # t is a point in time, find which turn interval contains it
        # binary search
        lo, hi = 0, turns_n - 1
        if t < turn_starts[0] or t >= turn_ends[-1]:
            return None
        while lo <= hi:
            mid = (lo + hi) // 2
            if t < turn_starts[mid]:
                hi = mid - 1
            elif t >= turn_ends[mid]:
                lo = mid + 1
            else:
                return assigned[mid]
        return None

    segments = []
    for i in range(len(bl) - 1):
        s = bl[i]
        e = bl[i + 1]
        if s >= e:
            continue
        person = base_person_at(s)
        # apply covers in order, later wins if covers this segment
        for cs, ce, cp in cover_list:
            if cs <= s and e <= ce:
                person = cp
        segments.append([s, e, person])

    # Merge adjacent segments with same person
    merged = []
    for s, e, p in segments:
        if merged and merged[-1][2] == p and merged[-1][1] == s:
            merged[-1][1] = e
        else:
            merged.append([s, e, p])

    # Compute points
    points = {p: 0 for p in people}

    def hours_weighted(s, e):
        # compute weighted hours between s and e, weekends count double
        total = 0.0
        cur = s
        while cur < e:
            day_start = datetime(cur.year, cur.month, cur.day)
            day_end = day_start + timedelta(days=1)
            seg_end = min(e, day_end)
            dur_hours = (seg_end - cur).total_seconds() / 3600.0
            weekday = day_start.weekday()  # 5=Sat,6=Sun
            weight = 2 if weekday >= 5 else 1
            total += dur_hours * weight
            cur = seg_end
        return total

    stretches_out = []
    for s, e, p in merged:
        stretches_out.append({
            "start": s.strftime("%Y-%m-%dT%H:%M"),
            "end": e.strftime("%Y-%m-%dT%H:%M"),
            "person": p
        })
        if p is not None:
            w = hours_weighted(s, e)
            pts = math.ceil(w - 1e-9)
            points[p] += pts

    points_list = [{"person": p, "points": points[p]} for p in people]
    points_list.sort(key=lambda x: (-x["points"], people.index(x["person"])))

    return {"stretches": stretches_out, "points": points_list}
