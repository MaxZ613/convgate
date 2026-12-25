import json
from datetime import datetime, timedelta
from math import ceil

def solve(data):
    people = data["people"]
    first_day = datetime.strptime(data["first_day"], "%Y-%m-%d")
    handover_time = datetime.strptime(data["handover"], "%H:%M").time()
    turn_days = data["turn_days"]
    turns = data["turns"]
    days_off_data = data["days_off"]
    swaps = data["swaps"]
    covers_data = data["covers"]
    report = data["report"]
    
    report_start = datetime.fromisoformat(report["start"])
    report_end = datetime.fromisoformat(report["end"])
    
    # Build days_off set for quick lookup
    days_off = {}
    for entry in days_off_data:
        person = entry["person"]
        date = datetime.strptime(entry["date"], "%Y-%m-%d").date()
        if person not in days_off:
            days_off[person] = set()
        days_off[person].add(date)
    
    # Calculate turn start and end times
    def get_turn_time(turn_num):
        # turn_num is 1-indexed
        offset_days = (turn_num - 1) * turn_days
        start = datetime.combine(first_day.date(), handover_time) + timedelta(days=offset_days)
        end = start + timedelta(days=turn_days)
        return start, end
    
    # Check if person is free for a turn
    def is_free(person, turn_num):
        start, end = get_turn_time(turn_num)
        if person not in days_off:
            return True
        # Check if any part of the turn falls on a day off
        current = start.date()
        while datetime.combine(current, datetime.min.time()) < end:
            if current in days_off[person]:
                return False
            current += timedelta(days=1)
        return True
    
    # Plan turns
    queue = list(people)
    turn_assignments = [None] * (turns + 1)  # 1-indexed
    
    for turn_num in range(1, turns + 1):
        assigned = False
        for i, person in enumerate(queue):
            # Check if person can take this turn
            prev_person = turn_assignments[turn_num - 1] if turn_num > 1 else None
            if person != prev_person and is_free(person, turn_num):
                turn_assignments[turn_num] = person
                queue.pop(i)
                queue.append(person)
                assigned = True
                break
        # If nobody can take it, the turn is vacant
    
    # Apply swaps
    for swap in swaps:
        turn1, turn2 = swap[0], swap[1]
        person1 = turn_assignments[turn1]
        person2 = turn_assignments[turn2]
        
        # Check if swap is valid
        can_swap = True
        if person1 is not None and not is_free(person1, turn2):
            can_swap = False
        if person2 is not None and not is_free(person2, turn1):
            can_swap = False
        
        if can_swap:
            turn_assignments[turn1], turn_assignments[turn2] = person2, person1
    
    # Build timeline of who is on call
    events = []
    for turn_num in range(1, turns + 1):
        start, end = get_turn_time(turn_num)
        person = turn_assignments[turn_num]
        events.append((start, end, person))
    
    # Apply covers
    for cover in covers_data:
        person = cover["person"]
        start = datetime.fromisoformat(cover["start"])
        end = datetime.fromisoformat(cover["end"])
        events.append((start, end, person, True))  # True indicates cover
    
    # Merge events into stretches within report time
    # First, collect all events with their times
    all_events = []
    for turn_num in range(1, turns + 1):
        start, end = get_turn_time(turn_num)
        person = turn_assignments[turn_num]
        all_events.append((start, end, person, False))  # False = turn
    
    for cover in covers_data:
        person = cover["person"]
        start = datetime.fromisoformat(cover["start"])
        end = datetime.fromisoformat(cover["end"])
        all_events.append((start, end, person, True))  # True = cover
    
    # Build timeline
    stretches = build_stretches(all_events, report_start, report_end)
    
    # Calculate points
    points_map = {person: 0 for person in people}
    for stretch in stretches:
        if stretch["person"] is not None:
            points = calculate_points(datetime.fromisoformat(stretch["start"]), datetime.fromisoformat(stretch["end"]))
            points_map[stretch["person"]] += points
    
    # Sort stretches
    stretches.sort(key=lambda x: x["start"])
    
    # Sort points
    points_list = sorted(
        [{"person": p, "points": points_map[p]} for p in people],
        key=lambda x: (-x["points"], people.index(x["person"]))
    )
    
    return {
        "stretches": [{**s, "start": s["start"][:16], "end": s["end"][:16]} for s in stretches],
        "points": points_list
    }

def build_stretches(events, report_start, report_end):
    # Create timeline of who is on call
    intervals = []
    for start, end, person, is_cover in events:
        # Clip to report time
        clipped_start = max(start, report_start)
        clipped_end = min(end, report_end)
        if clipped_start < clipped_end:
            intervals.append((clipped_start, clipped_end, person, is_cover))
    
    # Sort intervals by start time
    intervals.sort(key=lambda x: (x[0], x[1], x[2] or "", x[3]))
    
    # Merge overlapping intervals, with covers taking precedence
    stretches = []
    current_time = report_start
    
    # Create events at all boundaries
    times = set([report_start, report_end])
    for start, end, _, _ in intervals:
        times.add(start)
        times.add(end)
    
    times = sorted(times)
    
    for i in range(len(times) - 1):
        seg_start = times[i]
        seg_end = times[i + 1]
        
        # Find who is on call during this segment
        # Covers take precedence over turns
        person = None
        
        # First check turns
        for start, end, p, is_cover in intervals:
            if not is_cover and start <= seg_start and seg_end <= end:
                person = p
                break
        
        # Then check covers (they override)
        for start, end, p, is_cover in intervals:
            if is_cover and start <= seg_start and seg_end <= end:
                person = p
        
        if len(stretches) > 0 and stretches[-1]["person"] == person:
            stretches[-1]["end"] = seg_end.isoformat()
        else:
            stretches.append({
                "start": seg_start.isoformat(),
                "end": seg_end.isoformat(),
                "person": person
            })
    
    return stretches

def calculate_points(start, end):
    total_hours = 0
    current = start
    while current < end:
        next_day_start = datetime.combine(current.date() + timedelta(days=1), datetime.min.time())
        segment_end = min(end, next_day_start)
        
        hours = (segment_end - current).total_seconds() / 3600
        
        # Check if this day is weekend
        weekday = current.date().weekday()  # 0=Monday, 5=Saturday, 6=Sunday
        if weekday >= 5:
            hours *= 2
        
        total_hours += hours
        current = segment_end
    
    return ceil(round(total_hours * 60) / 60)
