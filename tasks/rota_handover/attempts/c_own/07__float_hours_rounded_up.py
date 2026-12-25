import json
from datetime import datetime, timedelta
from math import ceil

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
    
    # Parse days off into a set for quick lookup
    days_off_set = set()
    for entry in days_off:
        person = entry["person"]
        date = datetime.strptime(entry["date"], "%Y-%m-%d").date()
        days_off_set.add((person, date))
    
    # Generate turn schedule
    turn_schedule = [None] * (turns + 1)  # 1-indexed
    queue = list(people)
    
    for turn_num in range(1, turns + 1):
        turn_start = first_day + timedelta(days=(turn_num - 1) * turn_days)
        turn_start = turn_start.replace(hour=handover_time.hour, minute=handover_time.minute)
        turn_end = turn_start + timedelta(days=turn_days)
        
        # Find first person in queue who can take this turn
        assigned = False
        for i, person in enumerate(queue):
            # Check if person is free
            is_free = True
            current_date = turn_start.date()
            while datetime.combine(current_date, datetime.min.time()) < turn_end:
                if (person, current_date) in days_off_set:
                    is_free = False
                    break
                current_date += timedelta(days=1)
            
            # Check if previous turn was not for this person
            if turn_num > 1 and turn_schedule[turn_num - 1] == person:
                is_free = False
            
            if is_free:
                turn_schedule[turn_num] = person
                queue.pop(i)
                queue.append(person)
                assigned = True
                break
    
    # Apply swaps
    for swap_pair in swaps:
        turn1, turn2 = swap_pair
        person1 = turn_schedule[turn1]
        person2 = turn_schedule[turn2]
        
        # Check if swap is valid
        def can_take_turn(person, turn_num):
            if person is None:
                return True
            turn_start = first_day + timedelta(days=(turn_num - 1) * turn_days)
            turn_start = turn_start.replace(hour=handover_time.hour, minute=handover_time.minute)
            turn_end = turn_start + timedelta(days=turn_days)
            
            current_date = turn_start.date()
            while datetime.combine(current_date, datetime.min.time()) < turn_end:
                if (person, current_date) in days_off_set:
                    return False
                current_date += timedelta(days=1)
            return True
        
        if can_take_turn(person2, turn1) and can_take_turn(person1, turn2):
            turn_schedule[turn1], turn_schedule[turn2] = person2, person1
    
    # Apply covers
    cover_intervals = []
    for cover in covers:
        person = cover["person"]
        start = datetime.fromisoformat(cover["start"])
        end = datetime.fromisoformat(cover["end"])
        cover_intervals.append((start, end, person))
    
    # Build stretches from turn schedule and covers
    stretches = []
    current_person = None
    current_start = None
    
    cuts = sorted({report_start, report_end, *(t for s, e, _ in cover_intervals for t in (s, e) if report_start < t < report_end)})
    for turn_num, piece_start, piece_end in [(n, a, b) for n in range(1, turns + 1) for a, b in zip(cuts, cuts[1:])]:
        turn_start = first_day + timedelta(days=(turn_num - 1) * turn_days)
        turn_start = turn_start.replace(hour=handover_time.hour, minute=handover_time.minute)
        turn_end = turn_start + timedelta(days=turn_days)
        
        # Clip turn to report window
        clipped_start = max(turn_start, piece_start)
        clipped_end = min(turn_end, piece_end)
        
        if clipped_start >= clipped_end:
            continue
        
        # Determine who is on call during this turn (considering covers)
        on_call_person = turn_schedule[turn_num]
        
        # Check covers that apply to this turn
        for cover_start, cover_end, cover_person in reversed(cover_intervals):
            if cover_start < clipped_end and cover_end > clipped_start:
                on_call_person = cover_person
                break
        
        if on_call_person != current_person or current_start is None:
            if current_start is not None:
                stretches.append((current_start, clipped_start, current_person))
            current_person = on_call_person
            current_start = clipped_start
    
    if current_start is not None:
        stretches.append((current_start, report_end, current_person))
    
    # Calculate points
    points_map = {person: 0 for person in people}
    
    def is_weekend(date):
        return date.weekday() >= 5
    
    for start, end, person in stretches:
        if person is None:
            continue
        
        total_hours = 0
        current = start
        while current < end:
            next_day = (current + timedelta(days=1)).replace(hour=0, minute=0)
            period_end = min(next_day, end)
            
            hours_in_period = (period_end - current).total_seconds() / 3600
            if is_weekend(current.date()):
                hours_in_period *= 2
            
            total_hours += hours_in_period
            current = period_end
        
        points_map[person] += ceil(total_hours)
    
    # Format output
    stretches_output = []
    for start, end, person in stretches:
        stretches_output.append({
            "start": start.isoformat(timespec="minutes"),
            "end": end.isoformat(timespec="minutes"),
            "person": person
        })
    
    points_output = sorted(
        [{"person": person, "points": points_map[person]} for person in people],
        key=lambda x: (-x["points"], people.index(x["person"]))
    )
    
    return {
        "stretches": stretches_output,
        "points": points_output
    }
