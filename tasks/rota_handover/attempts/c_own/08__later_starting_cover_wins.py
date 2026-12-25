import json
from datetime import datetime, timedelta

def solve(data):
    people = data["people"]
    first_day = datetime.strptime(data["first_day"], "%Y-%m-%d")
    handover_time = datetime.strptime(data["handover"], "%H:%M").time()
    turn_days = data["turn_days"]
    turns = data["turns"]
    days_off = data["days_off"]
    swaps = data["swaps"]
    covers = data["covers"]
    report = data["report"]
    
    report_start = datetime.fromisoformat(report["start"])
    report_end = datetime.fromisoformat(report["end"])
    
    # Build days_off lookup
    days_off_set = set()
    for entry in days_off:
        person = entry["person"]
        date = datetime.strptime(entry["date"], "%Y-%m-%d").date()
        days_off_set.add((person, date))
    
    # Plan turns
    queue = people[:]
    turn_assignments = [None] * (turns + 1)  # 1-indexed
    
    for turn_num in range(1, turns + 1):
        turn_start = first_day.replace(hour=handover_time.hour, minute=handover_time.minute)
        turn_start += timedelta(days=(turn_num - 1) * turn_days)
        turn_end = turn_start + timedelta(days=turn_days)
        
        # Check who can take this turn
        assigned = False
        for i, person in enumerate(queue):
            # Check if free
            is_free = True
            current_date = turn_start.date()
            while datetime.combine(current_date, datetime.min.time()) < turn_end:
                if (person, current_date) in days_off_set:
                    is_free = False
                    break
                current_date += timedelta(days=1)
            
            # Check if turn before was not theirs
            prev_person = turn_assignments[turn_num - 1] if turn_num > 1 else None
            if person == prev_person:
                is_free = False
            
            if is_free:
                turn_assignments[turn_num] = person
                queue.pop(i)
                queue.append(person)
                assigned = True
                break
        
        if not assigned:
            turn_assignments[turn_num] = None
    
    # Apply swaps
    for swap in swaps:
        turn_a, turn_b = swap[0], swap[1]
        person_a = turn_assignments[turn_a]
        person_b = turn_assignments[turn_b]
        
        # Check if swap is valid
        turn_a_start = first_day.replace(hour=handover_time.hour, minute=handover_time.minute)
        turn_a_start += timedelta(days=(turn_a - 1) * turn_days)
        turn_a_end = turn_a_start + timedelta(days=turn_days)
        
        turn_b_start = first_day.replace(hour=handover_time.hour, minute=handover_time.minute)
        turn_b_start += timedelta(days=(turn_b - 1) * turn_days)
        turn_b_end = turn_b_start + timedelta(days=turn_days)
        
        def is_free_for_turn(person, turn_start, turn_end):
            if person is None:
                return True
            current_date = turn_start.date()
            while datetime.combine(current_date, datetime.min.time()) < turn_end:
                if (person, current_date) in days_off_set:
                    return False
                current_date += timedelta(days=1)
            return True
        
        valid = True
        if person_b and not is_free_for_turn(person_b, turn_a_start, turn_a_end):
            valid = False
        if person_a and not is_free_for_turn(person_a, turn_b_start, turn_b_end):
            valid = False
        
        if valid:
            turn_assignments[turn_a], turn_assignments[turn_b] = person_b, person_a
    
    # Build timeline of on-call person changes
    events = []
    for turn_num in range(1, turns + 1):
        turn_start = first_day.replace(hour=handover_time.hour, minute=handover_time.minute)
        turn_start += timedelta(days=(turn_num - 1) * turn_days)
        events.append((turn_start, turn_assignments[turn_num]))
    
    # Apply covers
    cover_intervals = []
    for cover in covers:
        person = cover["person"]
        start = datetime.fromisoformat(cover["start"])
        end = datetime.fromisoformat(cover["end"])
        cover_intervals.append((start, end, person))
    
    # Build stretches
    stretches_list = []
    current_time = report_start
    
    while current_time < report_end:
        # Find who is on call at current_time
        on_call_person = None
        
        # Find turn
        for turn_num in range(1, turns + 1):
            turn_start = first_day.replace(hour=handover_time.hour, minute=handover_time.minute)
            turn_start += timedelta(days=(turn_num - 1) * turn_days)
            turn_end = turn_start + timedelta(days=turn_days)
            
            if turn_start <= current_time < turn_end:
                on_call_person = turn_assignments[turn_num]
                break
        
        # Check covers
        for start, end, person in sorted(cover_intervals, key=lambda x: x[0]):
            if start <= current_time < end:
                on_call_person = person
        
        # Find next change
        next_change = report_end
        
        # Next turn
        for turn_num in range(1, turns + 1):
            turn_start = first_day.replace(hour=handover_time.hour, minute=handover_time.minute)
            turn_start += timedelta(days=(turn_num - 1) * turn_days)
            if turn_start > current_time:
                next_change = min(next_change, turn_start)
        
        # Next cover change
        for start, end, person in cover_intervals:
            if start > current_time:
                next_change = min(next_change, start)
            if end > current_time:
                next_change = min(next_change, end)
        
        stretch_end = min(next_change, report_end)
        if stretches_list and stretches_list[-1][2] == on_call_person:
            stretches_list[-1] = (stretches_list[-1][0], stretch_end, on_call_person)
        else:
            stretches_list.append((current_time, stretch_end, on_call_person))
        current_time = stretch_end
    
    # Calculate points
    points_map = {person: 0 for person in people}
    
    for start, end, person in stretches_list:
        if person is None:
            continue
        
        hours = 0
        current = start
        while current < end:
            next_day = (current + timedelta(days=1)).replace(hour=0, minute=0)
            segment_end = min(next_day, end)
            
            is_weekend = current.weekday() >= 5
            duration = (segment_end - current).total_seconds() / 3600
            if is_weekend:
                duration *= 2
            
            hours += duration
            current = segment_end
        
        points_map[person] += -(-round(hours * 60) // 60)  # Ceiling
    
    # Build output
    stretches_output = []
    for start, end, person in stretches_list:
        stretches_output.append({
            "start": start.isoformat(timespec="minutes"),
            "end": end.isoformat(timespec="minutes"),
            "person": person
        })
    
    points_output = []
    for person in sorted(people, key=lambda p: (-points_map[p], people.index(p))):
        points_output.append({
            "person": person,
            "points": int(points_map[person])
        })
    
    return {
        "stretches": stretches_output,
        "points": points_output
    }
