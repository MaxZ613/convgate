import json
from datetime import datetime, date, timedelta
import math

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
    report = data["report"]

    # Compute turn start times
    turn_start = []
    base_dt = datetime(first_day.year, first_day.month, first_day.day, handover_h, handover_m)
    for i in range(turns):
        turn_start.append(base_dt + timedelta(days=i * turn_days))
    
    turn_end = []
    for i in range(turns):
        turn_end.append(base_dt + timedelta(days=(i + 1) * turn_days))

    # Build days_off lookup: person -> set of dates
    days_off = {}
    for entry in days_off_data:
        p = entry["person"]
        d = date.fromisoformat(entry["date"])
        if p not in days_off:
            days_off[p] = set()
        days_off[p].add(d)

    def is_free_for_turn(person, turn_idx):
        # Check if any part of the turn falls on a day off for person
        if person not in days_off:
            return True
        offs = days_off[person]
        ts = turn_start[turn_idx]
        te = turn_end[turn_idx]
        # Iterate over dates covered by turn
        cur = date(ts.year, ts.month, ts.day)
        end_date = date(te.year, te.month, te.day)
        # The turn runs from ts to te
        # A day off on date d covers 00:00 to 24:00 of that date
        # So day d overlaps turn if turn_start < d+1 day 00:00 and turn_end > d 00:00
        while cur <= end_date:
            if cur in offs:
                # Check actual overlap
                day_start = datetime(cur.year, cur.month, cur.day, 0, 0)
                day_end = datetime(cur.year, cur.month, cur.day, 0, 0) + timedelta(days=1)
                if ts < day_end and te > day_start:
                    return False
            cur += timedelta(days=1)
        return True

    # Planning
    assignment = [None] * turns  # None = vacant
    queue = list(people)
    
    for i in range(turns):
        prev_person = assignment[i-1] if i > 0 else None
        # Find first person in queue who can take this turn
        found_idx = None
        for qi, person in enumerate(queue):
            if person == prev_person:
                continue
            if is_free_for_turn(person, i):
                found_idx = qi
                break
        if found_idx is not None:
            person = queue[found_idx]
            assignment[i] = person
            queue.pop(found_idx)
            queue.append(person)
        # else vacant, queue unchanged

    # Apply swaps (1-indexed)
    for swap in swaps_data:
        a, b = swap[0] - 1, swap[1] - 1
        pa, pb = assignment[a], assignment[b]
        # Check if swap is valid: pa must be free for turn b, pb must be free for turn a
        pa_free = (pa is None) or is_free_for_turn(pa, b)
        pb_free = (pb is None) or is_free_for_turn(pb, a)
        if pa_free and pb_free:
            assignment[a], assignment[b] = pb, pa

    # Build timeline of (datetime, person_or_none) segments from turns
    # Each turn is [turn_start[i], turn_end[i]) with assignment[i]
    
    # Parse report window
    rep_start = datetime.fromisoformat(report["start"])
    rep_end = datetime.fromisoformat(report["end"])

    # Build list of events: collect all breakpoints
    breakpoints = set()
    breakpoints.add(rep_start)
    breakpoints.add(rep_end)
    for i in range(turns):
        if turn_start[i] < rep_end and turn_end[i] > rep_start:
            breakpoints.add(turn_start[i])
            breakpoints.add(turn_end[i])
    
    # Parse covers
    covers = []
    for c in covers_data:
        cs = datetime.fromisoformat(c["start"])
        ce = datetime.fromisoformat(c["end"])
        covers.append((cs, ce, c["person"]))
        if cs < rep_end and ce > rep_start:
            breakpoints.add(cs)
            breakpoints.add(ce)

    sorted_bp = sorted(breakpoints)
    
    # For each interval between breakpoints, determine who's on call
    intervals = []  # (start, end, person_or_none)
    for i in range(len(sorted_bp) - 1):
        seg_start = sorted_bp[i]
        seg_end = sorted_bp[i+1]
        if seg_start >= rep_end or seg_end <= rep_start:
            continue
        # Clip to report window
        actual_start = max(seg_start, rep_start)
        actual_end = min(seg_end, rep_end)
        if actual_start >= actual_end:
            continue
        # Find which turn this falls in (use midpoint logic - any point works since no breakpoints inside)
        mid = actual_start
        # Find turn
        person = None
        for t in range(turns):
            if turn_start[t] <= mid < turn_end[t]:
                person = assignment[t]
                break
        # Apply covers (later covers override)
        for cs, ce, cp in covers:
            if cs <= mid < ce:
                person = cp
        intervals.append((actual_start, actual_end, person))

    # Merge consecutive intervals with same person into stretches
    stretches = []
    for interval in intervals:
        if stretches and stretches[-1][2] == interval[2] and stretches[-1][1] == interval[0]:
            stretches[-1] = (stretches[-1][0], interval[1], interval[2])
        else:
            stretches.append(list(interval))

    # Calculate points
    points = {p: 0 for p in people}
    
    for stretch in stretches:
        s, e, person = stretch[0], stretch[1], stretch[2]
        if person is None:
            continue
        # Calculate hours, counting weekend time double
        # Go minute by minute? No, too slow potentially. Go by day segments.
        total_minutes = 0.0
        cur = s
        while cur < e:
            # Find end of current calendar day
            next_day = datetime(cur.year, cur.month, cur.day) + timedelta(days=1)
            seg_end = min(e, next_day)
            minutes = (seg_end - cur).total_seconds() / 60
            wd = cur.weekday()  # 5=Saturday, 6=Sunday
            if wd >= 5:
                total_minutes += minutes * 2
            else:
                total_minutes += minutes
            cur = seg_end
        # Convert to hours and ceil
        hours = total_minutes / 60.0
        pts = math.ceil(hours)
        points[person] += pts

    # Format output
    out_stretches = []
    for s, e, person in stretches:
        out_stretches.append({
            "start": s.strftime("%Y-%m-%dT%H:%M"),
            "end": e.strftime("%Y-%m-%dT%H:%M"),
            "person": person
        })

    # Sort points: most first, ties in order of people
    out_points = []
    sorted_people = sorted(people, key=lambda p: (-points[p], people.index(p)))
    for p in sorted_people:
        out_points.append({"person": p, "points": points[p]})

    return {"stretches": out_stretches, "points": out_points}
