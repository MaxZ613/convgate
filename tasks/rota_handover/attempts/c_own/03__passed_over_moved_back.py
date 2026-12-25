import json
from datetime import datetime, timedelta
from collections import deque
from math import ceil

def solve(data):
    people = data["people"]
    first_day = datetime.strptime(data["first_day"], "%Y-%m-%d")
    handover_time = data["handover"]
    turn_days = data["turn_days"]
    turns = data["turns"]
    days_off_list = data["days_off"]
    swaps = data["swaps"]
    covers = data["covers"]
    report = data["report"]
    
    # Parse handover time
    h, m = map(int, handover_time.split(":"))
    handover = timedelta(hours=h, minutes=m)
    
    # Create set of days off per person
    days_off_per_person = {}
    for person in people:
        days_off_per_person[person] = set()
    for entry in days_off_list:
        person = entry["person"]
        date = datetime.strptime(entry["date"], "%Y-%m-%d").date()
        days_off_per_person[person].add(date)
    
    # Calculate turn start and end times
    turn_duration = timedelta(days=turn_days)
    turn_schedule = []
    for turn_num in range(turns):
        start_time = first_day + timedelta(days=turn_num * turn_days) + handover
        end_time = start_time + turn_duration
        turn_schedule.append((start_time, end_time))
    
    # Planning phase
    queue = deque(people)
    turn_assignments = [None] * turns
    
    for turn_num in range(turns):
        start_time, end_time = turn_schedule[turn_num]
        
        # Find person in queue who can take this turn
        found = False
        queue_len = len(queue)
        for _ in range(queue_len):
            person = queue.popleft()
            
            # Check if person is free
            is_free = True
            current_date = start_time.date()
            while current_date < end_time.date() or (current_date == end_time.date() and end_time.time() > datetime.min.time()):
                if current_date in days_off_per_person[person]:
                    is_free = False
                    break
                current_date += timedelta(days=1)
            
            # Check if previous turn was not for this person
            prev_ok = turn_num == 0 or turn_assignments[turn_num - 1] != person
            
            if is_free and prev_ok:
                turn_assignments[turn_num] = person
                queue.append(person)
                found = True
                break
            else:
                queue.append(person)
        
        if not found:
            turn_assignments[turn_num] = None
    
    # Apply swaps
    for swap_pair in swaps:
        turn1_idx, turn2_idx = swap_pair[0] - 1, swap_pair[1] - 1
        person1 = turn_assignments[turn1_idx]
        person2 = turn_assignments[turn2_idx]
        
        # Check if swap is valid
        start1, end1 = turn_schedule[turn1_idx]
        start2, end2 = turn_schedule[turn2_idx]
        
        can_swap = True
        
        # Check if person2 can take turn1
        if person2 is not None:
            is_free = True
            current_date = start1.date()
            while current_date < end1.date() or (current_date == end1.date() and end1.time() > datetime.min.time()):
                if current_date in days_off_per_person[person2]:
                    is_free = False
                    break
                current_date += timedelta(days=1)
            if not is_free:
                can_swap = False
        
        # Check if person1 can take turn2
        if person1 is not None and can_swap:
            is_free = True
            current_date = start2.date()
            while current_date < end2.date() or (current_date == end2.date() and end2.time() > datetime.min.time()):
                if current_date in days_off_per_person[person1]:
                    is_free = False
                    break
                current_date += timedelta(days=1)
            if not is_free:
                can_swap = False
        
        if can_swap:
            turn_assignments[turn1_idx], turn_assignments[turn2_idx] = person2, person1
    
    # Apply covers
    report_start = datetime.fromisoformat(report["start"])
    report_end = datetime.fromisoformat(report["end"])
    
    on_call_schedule = []
    for turn_num in range(turns):
        start_time, end_time = turn_schedule[turn_num]
        person = turn_assignments[turn_num]
        on_call_schedule.append((start_time, end_time, person))
    
    # Apply covers
    for cover in covers:
        cover_person = cover["person"]
        cover_start = datetime.fromisoformat(cover["start"])
        cover_end = datetime.fromisoformat(cover["end"])
        on_call_schedule.append((cover_start, cover_end, cover_person))
    
    # Build stretches
    stretches = []
    current_time = report_start
    
    while current_time < report_end:
        # Find who is on call at current_time
        on_call_person = None
        
        # Check covers (in reverse to get latest)
        for cover in reversed(covers):
            cover_person = cover["person"]
            cover_start = datetime.fromisoformat(cover["start"])
            cover_end = datetime.fromisoformat(cover["end"])
            if cover_start <= current_time < cover_end:
                on_call_person = cover_person
                break
        
        # If no cover, check turns
        if on_call_person is None:
            for turn_num in range(turns):
                start_time, end_time = turn_schedule[turn_num]
                if start_time <= current_time < end_time:
                    on_call_person = turn_assignments[turn_num]
                    break
        
        # Find end of this stretch
        stretch_end = report_end
        
        # Check when current turn ends
        for turn_num in range(turns):
            start_time, end_time = turn_schedule[turn_num]
            if start_time <= current_time < end_time:
                stretch_end = min(stretch_end, end_time)
                break
        
        # Check when covers change
        for cover in covers:
            cover_start = datetime.fromisoformat(cover["start"])
            cover_end = datetime.fromisoformat(cover["end"])
            if cover_start > current_time:
                stretch_end = min(stretch_end, cover_start)
            elif cover_end > current_time and cover_end <= stretch_end:
                # Cover ends during this potential stretch
                stretch_end = min(stretch_end, cover_end)
        
        # Clamp to report boundaries
        stretch_start = max(current_time, report_start)
        stretch_end = min(stretch_end, report_end)
        
        if stretches and stretches[-1]["person"] == on_call_person:
            stretch_start = datetime.fromisoformat(stretches.pop()["start"])
        if stretch_start < stretch_end:
            stretches.append({
                "start": stretch_start.isoformat(timespec="minutes"),
                "end": stretch_end.isoformat(timespec="minutes"),
                "person": on_call_person
            })
        
        current_time = stretch_end
    
    # Calculate points
    points_map = {person: 0 for person in people}
    
    for stretch in stretches:
        person = stretch["person"]
        if person is None:
            continue
        
        start = datetime.fromisoformat(stretch["start"])
        end = datetime.fromisoformat(stretch["end"])
        
        hours = 0.0
        current = start
        while current < end:
            next_day = (current + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
            period_end = min(next_day, end)
            
            period_duration = (period_end - current).total_seconds() / 3600
            
            # Check if this day is weekend
            is_weekend = current.weekday() >= 5  # 5 = Saturday, 6 = Sunday
            if is_weekend:
                period_duration *= 2
            
            hours += period_duration
            current = period_end
        
        points_map[person] += ceil(round(hours * 60) / 60)
    
    # Format output
    points_list = []
    for person in people:
        points_list.append({"person": person, "points": points_map[person]})
    
    # Sort by points descending, then by people order
    points_list.sort(key=lambda x: (-x["points"], people.index(x["person"])))
    
    return {
        "stretches": stretches,
        "points": points_list
    }
