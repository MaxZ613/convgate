import math
from datetime import datetime, date, timedelta
import json

def solve(data):
    people = data["people"]
    first_day = date.fromisoformat(data["first_day"])
    handover_time = data["handover"]  # "HH:MM"
    hh, mm = int(handover_time[:2]), int(handover_time[3:5])
    turn_days = data["turn_days"]
    turns = data["turns"]
    days_off = data.get("days_off", [])
    swaps = data.get("swaps", [])
    covers = data.get("covers", [])
    report = data["report"]
    
    # Compute turn start times (as datetime)
    first_turn_start = datetime(first_day.year, first_day.month, first_day.day, hh, mm)
    turn_duration = timedelta(days=turn_days)
    
    turn_starts = []
    for i in range(turns):
        turn_starts.append(first_turn_start + i * turn_duration)
    
    # Days off: person -> set of date objects
    days_off_map = {}
    for d in days_off:
        p = d["person"]
        dt = date.fromisoformat(d["date"])
        if p not in days_off_map:
            days_off_map[p] = set()
        days_off_map[p].add(dt)
    
    def person_free_for_turn(person, turn_idx):
        # Turn runs from turn_starts[turn_idx] to turn_starts[turn_idx] + turn_duration
        start = turn_starts[turn_idx]
        end = start + turn_duration
        # Check if any day off overlaps
        offs = days_off_map.get(person, set())
        if not offs:
            return True
        # Iterate over calendar dates that overlap with [start, end)
        # A day off for date d covers [d 00:00, d+1 00:00)
        # Overlap if start < d+1 00:00 and end > d 00:00
        cur = start.date()
        end_date = end.date()
        # We need dates from start.date() to end_date (inclusive potentially)
        d = cur
        while d <= end_date:
            if d in offs:
                # Check actual overlap
                day_start = datetime(d.year, d.month, d.day, 0, 0)
                day_end = day_start + timedelta(days=1)
                if start < day_end and end > day_start:
                    return False
            d += timedelta(days=1)
        return True
    
    # Planning
    planned = [None] * turns  # planned[i] = person or None
    queue = list(people)
    
    for i in range(turns):
        prev_person = planned[i-1] if i > 0 else None
        assigned = False
        for j, person in enumerate(queue):
            if person == prev_person:
                continue
            if person_free_for_turn(person, i):
                planned[i] = person
                queue.pop(j)
                queue.append(person)
                assigned = True
                break
        # If nobody can take it, vacant, queue stays
    
    # Apply swaps
    for swap in swaps:
        a, b = swap[0] - 1, swap[1] - 1  # 0-indexed
        pa = planned[a]
        pb = planned[b]
        # Check if swap is valid
        # After swap: turn a gets pb, turn b gets pa
        # Check pb is free for turn a (if pb is not None)
        # Check pa is free for turn b (if pa is not None)
        valid = True
        if pb is not None and not person_free_for_turn(pb, a):
            valid = False
        if pa is not None and not person_free_for_turn(pa, b):
            valid = False
        if valid:
            planned[a], planned[b] = pb, pa
    
    # Build timeline of on-call person at each minute within report
    report_start = datetime.fromisoformat(data["report"]["start"])
    report_end = datetime.fromisoformat(data["report"]["end"])
    
    # Build list of events (time, person_or_none) sorted by time
    # covering the report window
    # Key times: report_start, report_end, turn boundaries within report, cover boundaries within report
    
    events = set()
    events.add(report_start)
    events.add(report_end)
    
    for ts in turn_starts:
        if report_start < ts < report_end:
            events.add(ts)
    
    for cover in covers:
        cs = datetime.fromisoformat(cover["start"])
        ce = datetime.fromisoformat(cover["end"])
        if cs > report_start and cs < report_end:
            events.add(cs)
        if ce > report_start and ce < report_end:
            events.add(ce)
    
    events = sorted(events)
    
    # For each interval between consecutive events, determine who is on call
    def get_turn_person(dt):
        # Find which turn dt falls in
        for i in range(turns - 1, -1, -1):
            if dt >= turn_starts[i]:
                return planned[i]
        return None
    
    def get_on_call(dt):
        # Check covers in reverse order (last cover wins)
        result = None
        found_cover = False
        for cover in reversed(covers):
            cs = datetime.fromisoformat(cover["start"])
            ce = datetime.fromisoformat(cover["end"])
            if cs <= dt < ce:
                result = cover["person"]
                found_cover = True
                break
        if found_cover:
            return result
        return get_turn_person(dt)
    
    # Build stretches
    stretches = []
    for i in range(len(events) - 1):
        seg_start = events[i]
        seg_end = events[i+1]
        if seg_start >= report_end or seg_end <= report_start:
            continue
        # Use midpoint to determine who is on call
        mid = seg_start  # start of interval works since events are at boundaries
        person = get_on_call(mid)
        
        if stretches and stretches[-1]["person"] == person:
            stretches[-1]["end"] = seg_end
        else:
            stretches.append({"start": seg_start, "end": seg_end, "person": person})
    
    # Calculate points
    points_map = {p: 0 for p in people}
    
    def compute_points(start, end, person):
        if person is None:
            return
        # Iterate minute by minute? No, too slow. 
        # Instead, iterate day by day
        # Points = sum over hours, where weekend hours count double, rounded up per stretch
        # We need total "weighted hours" then ceil
        # A stretch from start to end: compute weighted minutes, then divide by 60, ceil
        
        total_weighted_minutes = 0
        cur = start
        while cur < end:
            # Find end of current calendar day
            cur_date = cur.date()
            next_day = datetime(cur_date.year, cur_date.month, cur_date.day) + timedelta(days=1)
            seg_end_local = min(end, next_day)
            minutes = int((seg_end_local - cur).total_seconds() / 60)
            weekday = cur_date.weekday()  # 5=Saturday, 6=Sunday
            if weekday >= 5:
                total_weighted_minutes += minutes * 2
            else:
                total_weighted_minutes += minutes
            cur = seg_end_local
        
        # Points = ceil(weighted_minutes / 60)
        pts = math.ceil(total_weighted_minutes / 60)
        points_map[person] = points_map.get(person, 0) + pts
    
    for s in stretches:
        compute_points(s["start"], s["end"], s["person"])
    
    # Format output
    def fmt_dt(dt):
        return dt.strftime("%Y-%m-%dT%H:%M")
    
    out_stretches = []
    for s in stretches:
        out_stretches.append({
            "start": fmt_dt(s["start"]),
            "end": fmt_dt(s["end"]),
            "person": s["person"]
        })
    
    # Points sorted: most points first, ties by people order
    out_points = []
    for p in people:
        out_points.append({"person": p, "points": points_map[p]})
    out_points.sort(key=lambda x: -x["points"])
    
    return {"stretches": out_stretches, "points": out_points}
