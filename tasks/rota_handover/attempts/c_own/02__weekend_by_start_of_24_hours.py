from datetime import datetime, timedelta
from math import ceil

def solve(data):
    people = data["people"]
    first_day = datetime.strptime(data["first_day"], "%Y-%m-%d")
    handover_time = datetime.strptime(data["handover"], "%H:%M").time()
    turn_days = data["turn_days"]
    turns_count = data["turns"]
    days_off_data = data["days_off"]
    swaps = data["swaps"]
    covers = data["covers"]
    report = data["report"]
    
    # Parse days off
    days_off = {}
    for entry in days_off_data:
        person = entry["person"]
        date = datetime.strptime(entry["date"], "%Y-%m-%d").date()
        if person not in days_off:
            days_off[person] = set()
        days_off[person].add(date)
    
    handover_dt = datetime.combine(first_day.date(), handover_time)
    
    # Planning phase
    turn_schedule = [None] * turns_count
    queue = list(people)
    
    for turn_num in range(turns_count):
        turn_start = handover_dt + timedelta(days=turn_num * turn_days)
        turn_end = turn_start + timedelta(days=turn_days)
        
        for i, person in enumerate(queue):
            # Check if person is free
            is_free = True
            
            # Check days off
            if person in days_off:
                current_date = turn_start.date()
                while datetime.combine(current_date, datetime.min.time()) < turn_end:
                    if current_date in days_off[person]:
                        is_free = False
                        break
                    current_date += timedelta(days=1)
            
            # Check previous turn
            if turn_num > 0 and turn_schedule[turn_num - 1] == person:
                is_free = False
            
            if is_free:
                turn_schedule[turn_num] = person
                queue.pop(i)
                queue.append(person)
                break
    
    # Apply swaps
    for swap in swaps:
        turn1_idx = swap[0] - 1
        turn2_idx = swap[1] - 1
        
        person1 = turn_schedule[turn1_idx]
        person2 = turn_schedule[turn2_idx]
        
        turn1_start = handover_dt + timedelta(days=turn1_idx * turn_days)
        turn1_end = turn1_start + timedelta(days=turn_days)
        turn2_start = handover_dt + timedelta(days=turn2_idx * turn_days)
        turn2_end = turn2_start + timedelta(days=turn_days)
        
        valid = True
        
        if person2 is not None and person2 in days_off:
            current_date = turn1_start.date()
            while datetime.combine(current_date, datetime.min.time()) < turn1_end:
                if current_date in days_off[person2]:
                    valid = False
                    break
                current_date += timedelta(days=1)
        
        if valid and person1 is not None and person1 in days_off:
            current_date = turn2_start.date()
            while datetime.combine(current_date, datetime.min.time()) < turn2_end:
                if current_date in days_off[person1]:
                    valid = False
                    break
                current_date += timedelta(days=1)
        
        if valid:
            turn_schedule[turn1_idx], turn_schedule[turn2_idx] = person2, person1
    
    # Build on-call schedule with covers
    report_start = datetime.fromisoformat(report["start"])
    report_end = datetime.fromisoformat(report["end"])
    
    # Create timeline of events
    events = []
    for turn_num in range(turns_count):
        turn_start = handover_dt + timedelta(days=turn_num * turn_days)
        events.append((turn_start, 'turn', turn_num))
    
    for cover in covers:
        cover_start = datetime.fromisoformat(cover["start"])
        cover_end = datetime.fromisoformat(cover["end"])
        events.append((cover_start, 'cover_start', cover["person"]))
        events.append((cover_end, 'cover_end', cover["person"]))
    
    events.sort()
    
    # Build stretches in report period
    stretches = []
    current_person = None
    stretch_start = report_start
    active_covers = []  # List of (person, end_time)
    current_turn_idx = 0
    
    # Find initial turn
    for i in range(turns_count):
        turn_start = handover_dt + timedelta(days=i * turn_days)
        turn_end = turn_start + timedelta(days=turn_days)
        if turn_start <= report_start < turn_end:
            current_turn_idx = i
            break
    
    def get_on_call_person(turn_idx, active_covers_list):
        if active_covers_list:
            running = [c["person"] for c in covers if any(p == c["person"] for p, _ in active_covers_list)
                       and datetime.fromisoformat(c["start"]) <= event_time < datetime.fromisoformat(c["end"])]
            return running[-1] if running else active_covers_list[-1][0]
        return turn_schedule[turn_idx]
    
    current_person = get_on_call_person(current_turn_idx, active_covers)
    
    def still_covers(p, time):
        return any(c["person"] == p and datetime.fromisoformat(c["start"]) <= time < datetime.fromisoformat(c["end"]) for c in covers)

    # Process events
    for event_time, event_type, event_value in events:
        if event_time <= report_start:
            if event_type == 'cover_start':
                active_covers.append((event_value, None))
                current_person = get_on_call_person(current_turn_idx, active_covers)
            elif event_type == 'cover_end':
                active_covers = [(p, t) for p, t in active_covers if p != event_value or still_covers(p, event_time)]
                current_person = get_on_call_person(current_turn_idx, active_covers)
            elif event_type == 'turn':
                current_turn_idx = event_value
                current_person = get_on_call_person(current_turn_idx, active_covers)
            continue
        
        if event_time >= report_end:
            break
        
        new_person = None
        
        if event_type == 'turn':
            current_turn_idx = event_value
            new_person = get_on_call_person(current_turn_idx, active_covers)
        elif event_type == 'cover_start':
            active_covers.append((event_value, event_time))
            new_person = get_on_call_person(current_turn_idx, active_covers)
        elif event_type == 'cover_end':
            active_covers = [(p, t) for p, t in active_covers if p != event_value or still_covers(p, event_time)]
            new_person = get_on_call_person(current_turn_idx, active_covers)
        
        if new_person != current_person:
            if stretch_start < event_time:
                stretches.append((stretch_start, event_time, current_person))
            current_person = new_person
            stretch_start = event_time
    
    if stretch_start < report_end:
        stretches.append((stretch_start, report_end, current_person))
    
    joined = []
    for start, end, person in stretches:
        if joined and joined[-1][2] == person:
            joined[-1] = (joined[-1][0], end, person)
        else:
            joined.append((start, end, person))
    stretches = joined

    # Calculate points
    points_map = {person: 0 for person in people}
    
    def is_weekend(date):
        return date.weekday() >= 5
    
    for start, end, person in stretches:
        if person is None:
            continue
        
        hours = 0.0
        current = start
        while current < end:
            next_day = datetime.combine((current + timedelta(days=1)).date(), current.time())
            block_end = min(next_day, end)
            block_hours = (block_end - current).total_seconds() / 3600
            
            multiplier = 2 if is_weekend(current.date()) else 1
            hours += block_hours * multiplier
            
            current = block_end
        
        points_map[person] += ceil(round(hours * 60) / 60)
    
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
