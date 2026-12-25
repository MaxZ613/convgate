import json
from datetime import datetime, timedelta
from math import ceil

def solve(data):
    people = data["people"]
    first_day = datetime.strptime(data["first_day"], "%Y-%m-%d")
    handover_time = datetime.strptime(data["handover"], "%H:%M").time()
    turn_days = data["turn_days"]
    turns = data["turns"]
    days_off_list = data["days_off"]
    swaps = data["swaps"]
    covers = data["covers"]
    report = data["report"]
    
    report_start = datetime.fromisoformat(report["start"])
    report_end = datetime.fromisoformat(report["end"])
    
    # Build days_off set for quick lookup
    days_off = {}
    for entry in days_off_list:
        person = entry["person"]
        date = datetime.strptime(entry["date"], "%Y-%m-%d").date()
        if person not in days_off:
            days_off[person] = set()
        days_off[person].add(date)
    
    # Calculate turn start and end times
    def get_turn_times(turn_num):
        start = first_day.replace(hour=handover_time.hour, minute=handover_time.minute)
        start += timedelta(days=turn_days * (turn_num - 1))
        end = start + timedelta(days=turn_days)
        return start, end
    
    # Check if person is free for a turn
    def is_free(person, turn_num):
        start, end = get_turn_times(turn_num)
        current_date = start.date()
        while datetime.combine(current_date, datetime.min.time()) < end:
            if person in days_off and current_date in days_off[person]:
                return False
            current_date += timedelta(days=1)
        return True
    
    # Plan turns
    turn_assignments = [None] * (turns + 1)  # 1-indexed
    queue = list(people)
    
    for turn_num in range(1, turns + 1):
        assigned = False
        for i, person in enumerate(queue):
            if is_free(person, turn_num):
                prev_turn = turn_num - 1
                if prev_turn == 0 or turn_assignments[prev_turn] != person:
                    turn_assignments[turn_num] = person
                    queue.pop(i)
                    queue.append(person)
                    assigned = True
                    break
    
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
    
    # Build timeline of on-call person at each moment
    cover_dict = {}
    for cover in covers:
        person = cover["person"]
        start = datetime.fromisoformat(cover["start"])
        end = datetime.fromisoformat(cover["end"])
        if (start, end) not in cover_dict:
            cover_dict[(start, end)] = []
        cover_dict[(start, end)].append(person)
    
    # Get covers in order (later ones override earlier)
    covers_sorted = sorted(covers, key=lambda x: (datetime.fromisoformat(x["start"]), datetime.fromisoformat(x["end"])))
    
    # Build stretches
    events = []
    for turn_num in range(1, turns + 1):
        start, end = get_turn_times(turn_num)
        person = turn_assignments[turn_num]
        events.append((start, end, person, 'turn'))
    
    for cover in covers_sorted:
        start = datetime.fromisoformat(cover["start"])
        end = datetime.fromisoformat(cover["end"])
        person = cover["person"]
        events.append((start, end, person, 'cover'))
    
    # Determine who is on call at each moment
    stretches = []
    current_person = None
    current_start = report_start
    
    # Create timeline of changes
    timeline = []
    for turn_num in range(1, turns + 1):
        start, end = get_turn_times(turn_num)
        timeline.append((start, 'turn', turn_num))
    
    for cover in covers_sorted:
        start = datetime.fromisoformat(cover["start"])
        end = datetime.fromisoformat(cover["end"])
        timeline.append((start, 'cover_start', cover["person"]))
        timeline.append((end, 'cover_end', cover["person"]))
    
    timeline.sort()
    
    # Simulate to determine on-call person
    active_covers = {}
    current_on_call = None
    stretch_start = report_start
    
    all_moments = set([report_start, report_end])
    for turn_num in range(1, turns + 1):
        start, end = get_turn_times(turn_num)
        all_moments.add(start)
        all_moments.add(end)
    for cover in covers_sorted:
        all_moments.add(datetime.fromisoformat(cover["start"]))
        all_moments.add(datetime.fromisoformat(cover["end"]))
    
    all_moments = sorted(all_moments)
    
    for idx, moment in enumerate(all_moments):
        if moment < report_start or moment >= report_end:
            continue
        
        # Determine who is on call at this moment
        on_call = None
        
        # Check which turn this is
        for turn_num in range(1, turns + 1):
            start, end = get_turn_times(turn_num)
            if start <= moment < end:
                on_call = turn_assignments[turn_num]
                break
        
        # Check covers (later ones override)
        for cover in covers_sorted:
            cstart = datetime.fromisoformat(cover["start"])
            cend = datetime.fromisoformat(cover["end"])
            if cstart <= moment < cend:
                on_call = cover["person"]
        
        if on_call != current_person:
            if moment > stretch_start:
                stretches.append({
                    "start": stretch_start.isoformat(timespec="minutes"),
                    "end": moment.isoformat(timespec="minutes"),
                    "person": current_person
                })
            current_person = on_call
            stretch_start = moment
    
    # Final stretch
    stretches.append({
        "start": stretch_start.isoformat(timespec="minutes"),
        "end": report_end.isoformat(timespec="minutes"),
        "person": current_person
    })
    
    # Calculate points
    def is_weekend(date):
        return date.weekday() >= 5
    
    points_dict = {person: 0 for person in people}
    
    for stretch in stretches:
        if stretch["person"] is None:
            continue
        person = stretch["person"]
        start = datetime.fromisoformat(stretch["start"])
        end = datetime.fromisoformat(stretch["end"])
        
        # Calculate hours with weekend multiplier
        current = start
        total_points = 0
        while current < end:
            next_day = current.replace(hour=0, minute=0) + timedelta(days=1)
            segment_end = min(end, next_day)
            
            hours = (segment_end - current).total_seconds() / 3600
            multiplier = 2 if is_weekend(current.date()) else 1
            total_points += hours * multiplier
            
            current = segment_end
        
        points_dict[person] += ceil(round(total_points * 60) / 60)
    
    points_list = [{"person": person, "points": points_dict[person]} for person in people]
    points_list.sort(key=lambda x: (-x["points"], people.index(x["person"])))
    
    return {
        "stretches": stretches,
        "points": points_list
    }
