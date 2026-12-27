import math
from datetime import datetime, date, timedelta

def solve(data):
    people = data["people"]
    first_day = date.fromisoformat(data["first_day"])
    handover_h, handover_m = map(int, data["handover"].split(":"))
    turn_days = data["turn_days"]
    turns_count = data["turns"]
    days_off_data = data["days_off"]
    swaps_data = data["swaps"]
    covers_data = data["covers"]
    report = data["report"]
    
    def turn_start_dt(i):
        d = first_day + timedelta(days=(i-1)*turn_days)
        return datetime(d.year, d.month, d.day, handover_h, handover_m)
    
    def turn_end_dt(i):
        d = first_day + timedelta(days=i*turn_days)
        return datetime(d.year, d.month, d.day, handover_h, handover_m)
    
    # Precompute turn starts/ends
    t_starts = [None] + [turn_start_dt(i) for i in range(1, turns_count+1)]
    t_ends = [None] + [turn_end_dt(i) for i in range(1, turns_count+1)]
    
    # Build days_off lookup
    days_off = {}
    for entry in days_off_data:
        p = entry["person"]
        d = date.fromisoformat(entry["date"])
        days_off.setdefault(p, set()).add(d)
    
    def is_free_for_turn(person, i):
        if person not in days_off:
            return True
        pdays = days_off[person]
        ts = t_starts[i]
        te = t_ends[i]
        # Check each calendar date that could overlap with [ts, te)
        cur_date = ts.date()
        end_date = te.date()
        while cur_date <= end_date:
            if cur_date in pdays:
                # Day [cur_date 00:00, cur_date+1 00:00) overlaps [ts, te)?
                day_s = datetime(cur_date.year, cur_date.month, cur_date.day)
                day_e = day_s + timedelta(days=1)
                if ts < day_e and te > day_s:
                    return False
            cur_date += timedelta(days=1)
        return True
    
    # Plan turns
    assignments = [None] * (turns_count + 1)  # 1-indexed
    queue = list(people)
    
    for i in range(1, turns_count + 1):
        prev_person = assignments[i-1] if i > 1 else None
        assigned = False
        for idx in range(len(queue)):
            person = queue[idx]
            if person == prev_person:
                continue
            if is_free_for_turn(person, i):
                assignments[i] = person
                queue.pop(idx)
                queue.append(person)
                assigned = True
                break
    
    # Apply swaps
    for swap in swaps_data:
        a, b = swap[0], swap[1]
        pa = assignments[a]
        pb = assignments[b]
        void = False
        if pb is not None and not is_free_for_turn(pb, a):
            void = True
        if not void and pa is not None and not is_free_for_turn(pa, b):
            void = True
        if not void:
            assignments[a], assignments[b] = pb, pa
    
    # Parse report times
    report_start = datetime.fromisoformat(report["start"])
    report_end = datetime.fromisoformat(report["end"])
    
    # Parse covers
    covers = []
    for c in covers_data:
        cs = datetime.fromisoformat(c["start"])
        ce = datetime.fromisoformat(c["end"])
        covers.append((cs, ce, c["person"]))
    
    # Collect all breakpoints within [report_start, report_end]
    breakpoints = set()
    breakpoints.add(report_start)
    breakpoints.add(report_end)
    
    for i in range(1, turns_count + 1):
        ts = t_starts[i]
        te = t_ends[i]
        if report_start < ts < report_end:
            breakpoints.add(ts)
        if report_start < te < report_end:
            breakpoints.add(te)
    
    for cs, ce, cp in covers:
        if report_start < cs < report_end:
            breakpoints.add(cs)
        if report_start < ce < report_end:
            breakpoints.add(ce)
    
    sorted_bp = sorted(breakpoints)
    
    # For each interval, determine who's on call
    def get_person_at(t):
        # Check covers: last one in list wins
        result = None
        found_cover = False
        for cs, ce, person in covers:
            if cs <= t < ce:
                result = person
                found_cover = True
        if found_cover:
            return result
        # Check turns
        for i in range(1, turns_count + 1):
            if t_starts[i] <= t < t_ends[i]:
                return assignments[i]
        return None
    
    # Build segments
    raw_segments = []
    for idx in range(len(sorted_bp) - 1):
        seg_s = sorted_bp[idx]
        seg_e = sorted_bp[idx + 1]
        person = get_person_at(seg_s)
        raw_segments.append((seg_s, seg_e, person))
    
    # Merge consecutive same-person segments
    merged = []
    for seg in raw_segments:
        if merged and merged[-1][2] == seg[2] and merged[-1][1] == seg[0]:
            merged[-1] = (merged[-1][0], seg[1], merged[-1][2])
        else:
            merged.append([seg[0], seg[1], seg[2]])
    
    # Format stretches
    stretches_out = []
    for seg in merged:
        stretches_out.append({
            "start": seg[0].strftime("%Y-%m-%dT%H:%M"),
            "end": seg[1].strftime("%Y-%m-%dT%H:%M"),
            "person": seg[2]
        })
    
    # Calculate points per stretch
    def compute_points(seg_start, seg_end):
        total_minutes = 0
        cur = seg_start
        while cur < seg_end:
            next_midnight = datetime(cur.year, cur.month, cur.day) + timedelta(days=1)
            chunk_end = min(next_midnight, seg_end)
            duration_minutes = int(round((chunk_end - cur).total_seconds() / 60))
            if cur.weekday() >= 5:  # Saturday=5, Sunday=6
                duration_minutes *= 2
            total_minutes += duration_minutes
            cur = chunk_end
        return math.ceil(total_minutes / 60)
    
    points = {p: 0 for p in people}
    for seg in merged:
        person = seg[2]
        if person is not None:
            pts = compute_points(seg[0], seg[1])
            points[person] += pts
    
    # Sort: most points first, ties by order in people
    people_order = {p: i for i, p in enumerate(people)}
    sorted_people = sorted(people, key=lambda p: (-points[p], people_order[p]))
    points_out = [{"person": p, "points": points[p]} for p in sorted_people]
    
    return {"stretches": stretches_out, "points": points_out}
