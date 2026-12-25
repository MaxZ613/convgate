import json
from datetime import datetime, timedelta
from math import ceil
from collections import deque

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
    
    # Parse days off
    days_off_dict = {}
    for entry in days_off:
        person = entry["person"]
        date = datetime.strptime(entry["date"], "%Y-%m-%d").date()
        if person not in days_off_dict:
            days_off_dict[person] = set()
        days_off_dict[person].add(date)
    
    # Generate turn schedule
    turn_schedule = [None] * (turns + 1)  # 1-indexed
    queue = deque(people)
    
    for turn_num in range(1, turns + 1):
        turn_start = first_day + timedelta(days=(turn_num - 1) * turn_days)
        turn_end = turn_start + timedelta(days=turn_days)
        turn_start_dt = datetime.combine(turn_start.date(), handover_time)
        turn_end_dt = datetime.combine(turn_end.date(), handover_time)
        
        assigned = False
        queue_len = len(queue)
        for _ in range(queue_len):
            person = queue.popleft()
            
            # Check if person is free
            is_free = True
            if person in days_off_dict:
                current_date = turn_start.date()
                while datetime.combine(current_date, datetime.min.time()) < turn_end_dt:
                    if current_date in days_off_dict[person]:
                        is_free = False
                        break
                    current_date += timedelta(days=1)
            
            # Check if previous turn was not for this person
            if turn_num > 1 and turn_schedule[turn_num - 1] == person:
                is_free = False
            
            if is_free:
                turn_schedule[turn_num] = person
                queue.append(person)
                assigned = True
                break
            else:
                queue.append(person)
        
        if not assigned:
            turn_schedule[turn_num] = None
    
    # Apply swaps
    for swap in swaps:
        turn_a, turn_b = swap[0], swap[1]
        person_a = turn_schedule[turn_a]
        person_b = turn_schedule[turn_b]
        
        # Check if swap is valid
        valid = True
        
        # Get turn times
        def get_turn_time(turn_num):
            start = first_day + timedelta(days=(turn_num - 1) * turn_days)
            end = start + timedelta(days=turn_days)
            return datetime.combine(start.date(), handover_time), datetime.combine(end.date(), handover_time)
        
        turn_a_start, turn_a_end = get_turn_time(turn_a)
        turn_b_start, turn_b_end = get_turn_time(turn_b)
        
        if person_b is not None:
            if person_b in days_off_dict:
                current_date = turn_a_start.date()
                while datetime.combine(current_date, datetime.min.time()) < turn_a_end:
                    if current_date in days_off_dict[person_b]:
                        valid = False
                        break
                    current_date += timedelta(days=1)
        
        if person_a is not None:
            if person_a in days_off_dict:
                current_date = turn_b_start.date()
                while datetime.combine(current_date, datetime.min.time()) < turn_b_end:
                    if current_date in days_off_dict[person_a]:
                        valid = False
                        break
                    current_date += timedelta(days=1)
        
        if valid:
            turn_schedule[turn_a], turn_schedule[turn_b] = turn_schedule[turn_b], turn_schedule[turn_a]
    
    # Apply covers
    cover_intervals = []
    for cover in covers:
        person = cover["person"]
        start = datetime.fromisoformat(cover["start"])
        end = datetime.fromisoformat(cover["end"])
        cover_intervals.append((start, end, person))
    
    # Build on-call schedule
    def get_person_on_call(dt):
        # Check covers in reverse order
        for start, end, person in reversed(cover_intervals):
            if start <= dt < end:
                return person
        
        # Find turn
        for turn_num in range(1, turns + 1):
            turn_start = first_day + timedelta(days=(turn_num - 1) * turn_days)
            turn_end = turn_start + timedelta(days=turn_days)
            turn_start_dt = datetime.combine(turn_start.date(), handover_time)
            turn_end_dt = datetime.combine(turn_end.date(), handover_time)
            
            if turn_start_dt <= dt < turn_end_dt:
                return turn_schedule[turn_num]
        
        return None
    
    # Build stretches
    stretches = []
    current_person = get_person_on_call(report_start)
    stretch_start = report_start
    
    changes = [report_end]
    changes += [datetime.combine(first_day.date(), handover_time) + timedelta(days=n * turn_days) for n in range(turns + 1)]
    changes += [t for start, end, _ in cover_intervals for t in (start, end)]
    dt = report_start
    while dt < report_end:
        next_dt = min(t for t in changes if t > dt)
        next_person = get_person_on_call(next_dt)
        
        if next_person != current_person and next_dt < report_end:
            stretches.append({
                "start": stretch_start.isoformat(timespec="minutes"),
                "end": next_dt.isoformat(timespec="minutes"),
                "person": current_person
            })
            current_person = next_person
            stretch_start = next_dt
        
        dt = next_dt
    
    stretches.append({
        "start": stretch_start.isoformat(timespec="minutes"),
        "end": report_end.isoformat(timespec="minutes"),
        "person": current_person
    })
    
    # Calculate points
    points_dict = {person: 0 for person in people}
    
    for stretch in stretches:
        person = stretch["person"]
        if person is None:
            continue
        
        start = datetime.fromisoformat(stretch["start"])
        end = datetime.fromisoformat(stretch["end"])
        
        hours = 0
        current = start
        while current < end:
            next_hour = min(current + timedelta(hours=1), current.replace(hour=0, minute=0) + timedelta(days=1))
            if next_hour > end:
                next_hour = end
            
            hour_duration = (next_hour - current).total_seconds() / 3600
            
            if current.weekday() >= 5:  # Saturday or Sunday
                hours += hour_duration * 2
            else:
                hours += hour_duration
            
            current = next_hour
        
        points_dict[person] += ceil(round(hours * 60) / 60)
    
    # Format output
    points_list = [{"person": person, "points": points_dict[person]} for person in people]
    points_list.sort(key=lambda x: (-x["points"], people.index(x["person"])))
    
    return {
        "stretches": stretches,
        "points": points_list
    }
