from datetime import datetime, timedelta, date
from collections import deque
import math


def parse_date(s):
    return datetime.strptime(s, "%Y-%m-%d").date()


def parse_time(s):
    h, m = s.split(":")
    return int(h), int(m)


def parse_dt(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M")


def solve(data):
    people = data["people"]
    first_day = parse_date(data["first_day"])
    hh, mm = parse_time(data["handover"])
    turn_days = data["turn_days"]
    turns_count = data["turns"]
    days_off = data["days_off"]
    swaps = data["swaps"]
    covers = data["covers"]
    report = data["report"]

    first_start = datetime(first_day.year, first_day.month, first_day.day, hh, mm)
    turn_len = timedelta(days=turn_days)

    # turn intervals
    turn_starts = []
    for i in range(turns_count):
        turn_starts.append(first_start + i * turn_len)
    # turn i (0-indexed) spans [turn_starts[i], turn_starts[i]+turn_len)

    # days off: map person -> set of dates
    days_off_map = {}
    for d in days_off:
        p = d["person"]
        dt = parse_date(d["date"])
        days_off_map.setdefault(p, set()).add(dt)

    def is_free(person, turn_idx):
        # check if any day off of person overlaps turn
        offs = days_off_map.get(person)
        if not offs:
            return True
        start = turn_starts[turn_idx]
        end = start + turn_len
        # iterate over dates touched by [start, end)
        d = start.date()
        end_date = end.date()
        # turn may end exactly at midnight (end.time()==00:00) meaning last day is day before end_date
        # Let's just iterate all dates from start.date() to the date of (end - 1 minute)
        last_moment = end - timedelta(minutes=1)
        last_date = last_moment.date()
        cur = d
        while cur <= last_date:
            if cur in offs:
                return True  # has a day off overlapping -> not free
            cur += timedelta(days=1)
        return False

    def free_for_turn(person, turn_idx):
        return not is_free(person, turn_idx)

    # Let's redo is_free properly: is_free returns True if free (no day off overlaps)
    def person_is_free(person, turn_idx):
        offs = days_off_map.get(person)
        if not offs:
            return True
        start = turn_starts[turn_idx]
        end = start + turn_len
        last_moment = end - timedelta(minutes=1)
        last_date = last_moment.date()
        cur = start.date()
        while cur <= last_date:
            if cur in offs:
                return False
            cur += timedelta(days=1)
        return True

    # Plan turns
    assignments = [None] * turns_count  # person or None (vacant)
    queue = deque(people)
    prev_person = None

    for t in range(turns_count):
        n = len(queue)
        chosen = None
        chosen_idx = None
        for idx in range(n):
            cand = queue[idx]
            if cand == prev_person:
                continue
            if not person_is_free(cand, t):
                continue
            chosen = cand
            chosen_idx = idx
            break
        if chosen is not None:
            # remove from queue at chosen_idx, append to back
            # rotate: queue is deque
            for _ in range(chosen_idx):
                queue.append(queue.popleft())
            queue.popleft()
            queue.append(chosen)
            assignments[t] = chosen
            prev_person = chosen
        else:
            assignments[t] = None
            prev_person = None

    # Apply swaps
    for (a, b) in swaps:
        ia = a - 1
        ib = b - 1
        pa = assignments[ia]
        pb = assignments[ib]
        # swap pa and pb
        # check validity
        valid = True
        if pa is not None:
            if not person_is_free(pa, ib):
                valid = False
        if pb is not None:
            if not person_is_free(pb, ia):
                valid = False
        if valid:
            assignments[ia], assignments[ib] = pb, pa

    # Build timeline of who is on call, as list of (start, end, person) for the whole rota
    # from assignments
    base_intervals = []
    for i in range(turns_count):
        start = turn_starts[i]
        end = start + turn_len
        base_intervals.append([start, end, assignments[i]])

    # Apply covers: later covers override earlier ones where overlapping
    # We'll build a list of events (cover intervals) and apply them by splitting base_intervals
    
    # First, need to clip covers to the rota range? Covers may lie outside rota.
    rota_start = turn_starts[0]
    rota_end = turn_starts[-1] + turn_len

    cover_list = []
    for c in covers:
        cs = parse_dt(c["start"])
        ce = parse_dt(c["end"])
        # clip to rota
        cs2 = max(cs, rota_start)
        ce2 = min(ce, rota_end)
        if cs2 < ce2:
            cover_list.append((cs2, ce2, c["person"]))

    # Apply covers in order, later ones override earlier ones on overlap.
    # Use a sweep: collect all boundary points and determine final person per segment
    # We combine base_intervals as segments, then apply covers on top.

    # Build full timeline segments as list of (start, end, person) - base
    segments = [(s, e, p) for (s, e, p) in base_intervals]

    # To apply covers properly with "later in list wins", process covers in order and 
    # for each cover, split segments covered and overwrite, with later covers having priority
    # over earlier covers too.

    # We'll do this by maintaining a sorted list of boundary points and a function to find who's on call
    # at any point in time, by checking covers from last to first (the last applicable cover wins),
    # else fall back to base assignment.

    # Collect all boundary points: turn boundaries, cover boundaries, report boundaries
    boundaries = set()
    boundaries.add(rota_start)
    boundaries.add(rota_end)
    for (s, e, p) in base_intervals:
        boundaries.add(s)
        boundaries.add(e)
    for (s, e, p) in cover_list:
        boundaries.add(s)
        boundaries.add(e)
    report_start = parse_dt(report["start"])
    report_end = parse_dt(report["end"])
    boundaries.add(report_start)
    boundaries.add(report_end)

    # clip boundaries to report range for efficiency region, but also need base info
    sorted_bounds = sorted(b for b in boundaries if report_start <= b <= report_end)
    if not sorted_bounds or sorted_bounds[0] != report_start:
        sorted_bounds = [report_start] + sorted_bounds
    if sorted_bounds[-1] != report_end:
        sorted_bounds = sorted_bounds + [report_end]
    sorted_bounds = sorted(set(sorted_bounds))

    def base_person_at(t):
        # find which turn interval contains t
        # t is within [rota_start, rota_end]
        if t < rota_start or t >= rota_end:
            return None
        idx = int((t - rota_start) / turn_len)
        # adjust if off due to float issues - use exact calc
        # turn_len is timedelta, do integer division
        delta = t - rota_start
        idx = delta // turn_len
        if idx >= turns_count:
            idx = turns_count - 1
        # verify
        while idx > 0 and turn_starts[idx] > t:
            idx -= 1
        while idx < turns_count - 1 and turn_starts[idx + 1] <= t:
            idx += 1
        return assignments[idx]

    def cover_person_at(t):
        for (s, e, p) in reversed(cover_list):
            if s <= t < e:
                return p
        return None

    def person_at(t):
        cp = cover_person_at(t)
        if cp is not None:
            return cp
        return base_person_at(t)
    
    # But cover_person_at returning None could mean "no cover applies" - but what if cover person is explicitly None? 
    # covers always have a person (not vacant), per spec "its person is on call" - so cover always assigns a real person.
    
    # Now build segments between consecutive boundaries
    raw_segments = []
    for i in range(len(sorted_bounds) - 1):
        s = sorted_bounds[i]
        e = sorted_bounds[i + 1]
        if s >= e:
            continue
        p = person_at(s)
        raw_segments.append((s, e, p))

    # Merge consecutive segments with same person
    merged = []
    for (s, e, p) in raw_segments:
        if merged and merged[-1][2] == p and merged[-1][1] == s:
            merged[-1] = (merged[-1][0], e, p)
        else:
            merged.append((s, e, p))

    # Compute points
    points = {p: 0.0 for p in people}
    # we need rounding up per stretch, sum as integer points per stretch then sum
    points_int = {p: 0 for p in people}

    def hours_weighted(s, e):
        # compute total weighted hours between s and e (datetime), weekends count double
        total = 0.0
        cur = s
        while cur < e:
            # find end of this day (midnight) or e, whichever comes first
            next_midnight = datetime(cur.year, cur.month, cur.day) + timedelta(days=1)
            seg_end = min(e, next_midnight)
            dur_hours = (seg_end - cur).total_seconds() / 3600.0
            weight = 2 if cur.weekday() >= 5 else 1  # Saturday=5, Sunday=6
            total += dur_hours * weight
            cur = seg_end
        return total

    for (s, e, p) in merged:
        if p is None:
            continue
        w = hours_weighted(s, e)
        pts = math.ceil(w - 1e-9)  # avoid float issues rounding up exact integers incorrectly
        # Actually need careful rounding: round up to whole number exactly.
        # Use a more precise approach: use fractions or round with tolerance.
        # Let's recompute with tolerance for floating point errors.
        pts = math.ceil(round(w, 6))
        points_int[p] = points_int.get(p, 0) + pts

    # Build output stretches
    stretches_out = []
    for (s, e, p) in merged:
        stretches_out.append({
            "start": s.strftime("%Y-%m-%dT%H:%M"),
            "end": e.strftime("%Y-%m-%dT%H:%M"),
            "person": p
        })

    # Build points output, sorted by points desc, then by original people order
    people_order = {p: i for i, p in enumerate(people)}
    points_list = [{"person": p, "points": points_int.get(p, 0)} for p in people]
    points_list.sort(key=lambda x: (-x["points"], people_order[x["person"]]))

    return {"stretches": stretches_out, "points": points_list}
