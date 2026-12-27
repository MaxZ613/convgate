import math
from datetime import datetime, date, timedelta

def solve(data):
    people = data["people"]
    first_day = date.fromisoformat(data["first_day"])
    handover_time = data["handover"]
    turn_days = data["turn_days"]
    turns_count = data["turns"]
    days_off_list = data["days_off"]
    swaps = data["swaps"]
    covers = data["covers"]
    report = data["report"]
    
    hh, mm = map(int, handover_time.split(":"))
    
    first_dt = datetime(first_day.year, first_day.month, first_day.day, hh, mm)
    turn_duration = timedelta(days=turn_days)
    
    turn_starts = [first_dt + i * turn_duration for i in range(turns_count)]
    turn_ends = [turn_starts[i] + turn_duration for i in range(turns_count)]
    
    # days_off: for each person, set of dates
    days_off_map = {}
    for entry in days_off_list:
        p = entry["person"]
        d = date.fromisoformat(entry["date"])
        if p not in days_off_map:
            days_off_map[p] = set()
        days_off_map[p].add(d)
    
    def person_free_for_turn(person, turn_idx):
        off_days = days_off_map.get(person, set())
        if not off_days:
            return True
        ts = turn_starts[turn_idx]
        te = turn_ends[turn_idx]
        # Dates covered: from date of ts to date of te-epsilon
        cur_date = date(ts.year, ts.month, ts.day)
        # End: if te is exactly midnight, the previous date is the last
        te_date = date(te.year, te.month, te.day)
        if te.hour == 0 and te.minute == 0:
            te_date = te_date - timedelta(days=1)
        while cur_date <= te_date:
            if cur_date in off_days:
                return False
            cur_date += timedelta(days=1)
        return True
    
    # Planning
    assignments = [None] * turns_count
    queue = list(people)
    
    for i in range(turns_count):
        prev_person = assignments[i-1] if i > 0 else None
        for qi in range(len(queue)):
            person = queue[qi]
            if person == prev_person:
                continue
            if person_free_for_turn(person, i):
                assignments[i] = person
                queue.pop(qi)
                queue.append(person)
                break
        # if nobody: vacant, queue unchanged
    
    # Apply swaps
    for swap in swaps:
        a, b = swap[0] - 1, swap[1] - 1
        pa, pb = assignments[a], assignments[b]
        a_ok = (pb is None) or person_free_for_turn(pb, a)
        b_ok = (pa is None) or person_free_for_turn(pa, b)
        if a_ok and b_ok:
            assignments[a], assignments[b] = pb, pa
    
    report_start = datetime.fromisoformat(report["start"])
    report_end = datetime.fromisoformat(report["end"])
    
    # Collect all breakpoints within report
    breakpoints = set()
    breakpoints.add(report_start)
    breakpoints.add(report_end)
    
    for i in range(turns_count):
        for dt in [turn_starts[i], turn_ends[i]]:
            if report_start < dt < report_end:
                breakpoints.add(dt)
    
    for cover in covers:
        cs = datetime.fromisoformat(cover["start"])
        ce = datetime.fromisoformat(cover["end"])
        for dt in [cs, ce]:
            if report_start < dt < report_end:
                breakpoints.add(dt)
    
    breakpoints = sorted(breakpoints)
    
    def get_turn_person(dt):
        for i in range(turns_count):
            if turn_starts[i] <= dt < turn_ends[i]:
                return assignments[i]
        return None
    
    def get_on_call(dt):
        # Last cover wins
        result = None
        found_cover = False
        for cover in covers:
            cs = datetime.fromisoformat(cover["start"])
            ce = datetime.fromisoformat(cover["end"])
            if cs <= dt < ce:
                result = cover["person"]
                found_cover = True
        if found_cover:
            return result
        return get_turn_person(dt)
    
    # Build segments between breakpoints
    segments = []
    for i in range(len(breakpoints) - 1):
        seg_start = breakpoints[i]
        seg_end = breakpoints[i+1]
        person = get_on_call(seg_start)
        segments.append([seg_start, seg_end, person])
    
    # Merge consecutive segments
    stretches = []
    for seg in segments:
        if stretches and stretches[-1][2] == seg[2]:
            stretches[-1][1] = seg[1]
        else:
            stretches.append(seg)
    
    # Compute points per stretch
    points_map = {p: 0 for p in people}
    
    for s, e, person in stretches:
        if person is None or person not in points_map:
            continue
        total_minutes = 0.0
        cur = s
        while cur < e:
            next_day = datetime(cur.year, cur.month, cur.day) + timedelta(days=1)
            seg_end_t = min(next_day, e)
            minutes = (seg_end_t - cur).total_seconds() / 60.0
            if cur.weekday() >= 5:  # Saturday=5, Sunday=6
                minutes *= 2
            total_minutes += minutes
            cur = seg_end_t
        hours = total_minutes / 60.0
        pts = math.ceil(hours)
        points_map[person] += pts
    
    # Output
    out_stretches = []
    for s, e, person in stretches:
        out_stretches.append({
            "start": s.strftime("%Y-%m-%dT%H:%M"),
            "end": e.strftime("%Y-%m-%dT%H:%M"),
            "person": person
        })
    
    points_list = [{"person": p, "points": points_map[p]} for p in people]
    points_list.sort(key=lambda x: -x["points"])
    
    return {"stretches": out_stretches, "points": points_list}
