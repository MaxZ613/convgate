import json
from datetime import datetime, timedelta
from collections import deque
from math import ceil

def solve(data):
    people = data["people"]
    first_day = datetime.fromisoformat(data["first_day"])
    handover_time = datetime.strptime(data["handover"], "%H:%M").time()
    turn_days = data["turn_days"]
    turns = data["turns"]
    days_off = data["days_off"]
    swaps = data["swaps"]
    covers = data["covers"]
    report = data["report"]
    
    # Parse report times
    report_start = datetime.fromisoformat(report["start"])
    report_end = datetime.fromisoformat(report["end"])
    
    # Create a set of days off for each person
    days_off_dict = {}
    for person in people:
        days_off_dict[person] = set()
    for day_off in days_off:
        person = day_off["person"]
        date = datetime.fromisoformat(day_off["date"]).date()
        days_off_dict[person].add(date)
    
    # Calculate turn start and end times
    def get_turn_time(turn_num):
        start = first_day + timedelta(days=(turn_num - 1) * turn_days)
        start = start.replace(hour=handover_time.hour, minute=handover_time.minute)
        end = start + timedelta(days=turn_days)
        return start, end
    
    # Check if person is free for a turn
    def is_free(person, turn_num):
        start, end = get_turn_time(turn_num)
        current_date = start.date()
        while datetime.combine(current_date, datetime.min.time()) < end:
            if current_date in days_off_dict[person]:
                return False
            current_date += timedelta(days=1)
        return True
    
    # Plan the rota
    queue = deque(people)
    rota = [None] * (turns + 1)  # 1-indexed
    
    for turn_num in range(1, turns + 1):
        assigned = False
        queue_len = len(queue)
        for _ in range(queue_len):
            person = queue.popleft()
            if is_free(person, turn_num) and (turn_num == 1 or rota[turn_num - 1] != person):
                rota[turn_num] = person
                queue.append(person)
                assigned = True
                break
            else:
                queue.append(person)
        if not assigned:
            rota[turn_num] = None
    
    # Apply swaps
    for swap in swaps:
        turn1, turn2 = swap[0], swap[1]
        person1 = rota[turn1]
        person2 = rota[turn2]
        
        # Check if swap is valid
        can_swap = True
        if person1 is not None and not is_free(person1, turn2):
            can_swap = False
        if person2 is not None and not is_free(person2, turn1):
            can_swap = False
        
        if can_swap:
            rota[turn1], rota[turn2] = person2, person1
    
    # Build timeline of who's on call
    timeline = []
    for turn_num in range(1, turns + 1):
        start, end = get_turn_time(turn_num)
        person = rota[turn_num]
        timeline.append((start, end, person))
    
    # Apply covers
    for cover in covers:
        person = cover["person"]
        start = datetime.fromisoformat(cover["start"])
        end = datetime.fromisoformat(cover["end"])
        
        new_timeline = []
        for t_start, t_end, t_person in timeline:
            if end <= t_start or start >= t_end:
                new_timeline.append((t_start, t_end, t_person))
            else:
                if t_start < start:
                    new_timeline.append((t_start, start, t_person))
                new_timeline.append((max(t_start, start), min(t_end, end), person))
                if end < t_end:
                    new_timeline.append((end, t_end, t_person))
        timeline = new_timeline
    
    # Sort and merge timeline
    timeline.sort()
    merged_timeline = []
    for start, end, person in timeline:
        if merged_timeline and merged_timeline[-1][2] == person and merged_timeline[-1][1] == start:
            merged_timeline[-1] = (merged_timeline[-1][0], end, person)
        else:
            merged_timeline.append((start, end, person))
    
    # Clip to report period and generate stretches
    stretches = []
    for start, end, person in merged_timeline:
        clipped_start = max(start, report_start)
        clipped_end = min(end, report_end)
        if clipped_start < clipped_end:
            stretches.append((clipped_start, clipped_end, person))
    
    # Fill gaps
    final_stretches = []
    current = report_start
    for start, end, person in stretches:
        if current < start:
            final_stretches.append((current, start, None))
        final_stretches.append((start, end, person))
        current = end
    if current < report_end:
        final_stretches.append((current, report_end, None))
    
    # Calculate points
    points_dict = {person: 0 for person in people}
    
    for start, end, person in final_stretches:
        if person is None:
            continue
        
        hours = 0
        current = start
        while current < end:
            next_day = current.replace(hour=0, minute=0) + timedelta(days=1)
            segment_end = min(end, next_day)
            
            is_weekend = current.date().weekday() >= 5
            duration = (segment_end - current).total_seconds() / 3600
            if is_weekend:
                duration *= 2
            
            hours += duration
            current = segment_end
        
        points_dict[person] += ceil(round(hours * 60) / 60)
    
    # Format output
    stretches_output = []
    for start, end, person in final_stretches:
        stretches_output.append({
            "start": start.isoformat(timespec="minutes"),
            "end": end.isoformat(timespec="minutes"),
            "person": person
        })
    
    points_output = sorted(
        [{"person": p, "points": points_dict[p]} for p in people],
        key=lambda x: (-x["points"], people.index(x["person"]))
    )
    
    return {
        "stretches": stretches_output,
        "points": points_output
    }
