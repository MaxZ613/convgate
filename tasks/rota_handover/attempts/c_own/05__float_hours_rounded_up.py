import json
from datetime import datetime, timedelta
from math import ceil

def solve(data):
    people = data["people"]
    first_day = datetime.strptime(data["first_day"], "%Y-%m-%d")
    handover_time = data["handover"]
    handover = datetime.strptime(handover_time, "%H:%M").time()
    turn_days = data["turn_days"]
    turns = data["turns"]
    days_off = data["days_off"]
    swaps = data["swaps"]
    covers = data["covers"]
    report = data["report"]
    
    # Parse report times
    report_start = datetime.fromisoformat(report["start"])
    report_end = datetime.fromisoformat(report["end"])
    
    # Build days_off lookup
    days_off_set = set()
    for entry in days_off:
        person = entry["person"]
        date = datetime.strptime(entry["date"], "%Y-%m-%d").date()
        days_off_set.add((person, date))
    
    # Plan turns
    queue = list(people)
    turn_schedule = {}  # turn_num -> person or None
    
    for turn_num in range(1, turns + 1):
        turn_start = first_day + timedelta(days=(turn_num - 1) * turn_days)
        turn_start = turn_start.replace(hour=handover.hour, minute=handover.minute)
        turn_end = turn_start + timedelta(days=turn_days)
        
        # Check who can take this turn
        assigned = False
        for i, person in enumerate(queue):
            # Check if free
            free = True
            current_date = turn_start.date()
            while datetime.combine(current_date, datetime.min.time()) < turn_end:
                if (person, current_date) in days_off_set:
                    free = False
                    break
                current_date += timedelta(days=1)
            
            # Check if previous turn was not theirs
            prev_different = turn_num == 1 or turn_schedule.get(turn_num - 1) != person
            
            if free and prev_different:
                turn_schedule[turn_num] = person
                queue.pop(i)
                queue.append(person)
                assigned = True
                break
        
        if not assigned:
            turn_schedule[turn_num] = None
    
    # Apply swaps
    for swap in swaps:
        turn1, turn2 = swap[0], swap[1]
        person1 = turn_schedule.get(turn1)
        person2 = turn_schedule.get(turn2)
        
        # Check if swap is valid
        turn1_start = first_day + timedelta(days=(turn1 - 1) * turn_days)
        turn1_start = turn1_start.replace(hour=handover.hour, minute=handover.minute)
        turn1_end = turn1_start + timedelta(days=turn_days)
        
        turn2_start = first_day + timedelta(days=(turn2 - 1) * turn_days)
        turn2_start = turn2_start.replace(hour=handover.hour, minute=handover.minute)
        turn2_end = turn2_start + timedelta(days=turn_days)
        
        def can_take_turn(person, start, end):
            if person is None:
                return True
            current_date = start.date()
            while datetime.combine(current_date, datetime.min.time()) < end:
                if (person, current_date) in days_off_set:
                    return False
                current_date += timedelta(days=1)
            return True
        
        valid = True
        if person1 is not None and not can_take_turn(person1, turn2_start, turn2_end):
            valid = False
        if person2 is not None and not can_take_turn(person2, turn1_start, turn1_end):
            valid = False
        
        if valid:
            turn_schedule[turn1], turn_schedule[turn2] = person2, person1
    
    # Apply covers
    cover_intervals = []
    for cover in covers:
        person = cover["person"]
        start = datetime.fromisoformat(cover["start"])
        end = datetime.fromisoformat(cover["end"])
        cover_intervals.append((start, end, person))
    
    # Build on-call schedule within report period
    def get_on_call_person(dt):
        # Find which turn this datetime falls into
        for turn_num in range(1, turns + 1):
            turn_start = first_day + timedelta(days=(turn_num - 1) * turn_days)
            turn_start = turn_start.replace(hour=handover.hour, minute=handover.minute)
            turn_end = turn_start + timedelta(days=turn_days)
            
            if turn_start <= dt < turn_end:
                person = turn_schedule.get(turn_num)
                
                # Check covers
                for cover_start, cover_end, cover_person in cover_intervals:
                    if cover_start <= dt < cover_end:
                        person = cover_person
                
                return person
        return None
    
    # Build stretches
    stretches = []
    current_person = None
    stretch_start = report_start
    
    changes = [report_end]
    changes += [datetime.combine(first_day.date(), handover) + timedelta(days=n * turn_days) for n in range(turns + 1)]
    changes += [t for start, end, _ in cover_intervals for t in (start, end)]
    current = report_start
    while current < report_end:
        person = get_on_call_person(current)
        
        if person != current_person:
            if current > stretch_start:
                stretches.append({
                    "start": stretch_start.isoformat(timespec="minutes"),
                    "end": current.isoformat(timespec="minutes"),
                    "person": current_person
                })
            current_person = person
            stretch_start = current
        
        current = min(t for t in changes if t > current)
    
    # Final stretch
    if current_person is not None or report_end > stretch_start:
        stretches.append({
            "start": stretch_start.isoformat(timespec="minutes"),
            "end": report_end.isoformat(timespec="minutes"),
            "person": current_person
        })
    
    # Calculate points
    points_map = {person: 0 for person in people}
    
    for stretch in stretches:
        if stretch["person"] is None:
            continue
        
        person = stretch["person"]
        start = datetime.fromisoformat(stretch["start"])
        end = datetime.fromisoformat(stretch["end"])
        
        hours = 0.0
        current = start
        while current < end:
            next_hour = min(current + timedelta(hours=1), current.replace(hour=0, minute=0) + timedelta(days=1))
            if next_hour > end:
                next_hour = end
            
            duration = (next_hour - current).total_seconds() / 3600.0
            
            # Check if weekend
            is_weekend = current.weekday() >= 5
            multiplier = 2 if is_weekend else 1
            
            hours += duration * multiplier
            current = next_hour
        
        points_map[person] += ceil(hours)
    
    # Format output
    points_list = [
        {"person": person, "points": points_map[person]}
        for person in people
    ]
    points_list.sort(key=lambda x: (-x["points"], people.index(x["person"])))
    
    return {
        "stretches": stretches,
        "points": points_list
    }
