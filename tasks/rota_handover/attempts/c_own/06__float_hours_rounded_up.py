import json
from datetime import datetime, timedelta
from math import ceil

def solve(data):
    people = data["people"]
    first_day = datetime.strptime(data["first_day"], "%Y-%m-%d")
    handover_time = datetime.strptime(data["handover"], "%H:%M").time()
    handover = datetime.combine(first_day.date(), handover_time)
    turn_days = data["turn_days"]
    turns_count = data["turns"]
    days_off_list = data["days_off"]
    swaps = data["swaps"]
    covers = data["covers"]
    report = data["report"]
    
    report_start = datetime.fromisoformat(report["start"])
    report_end = datetime.fromisoformat(report["end"])
    
    # Build days_off set for quick lookup
    days_off_set = {}
    for entry in days_off_list:
        person = entry["person"]
        date = datetime.strptime(entry["date"], "%Y-%m-%d").date()
        if person not in days_off_set:
            days_off_set[person] = set()
        days_off_set[person].add(date)
    
    # Calculate turn times
    turn_times = []
    current = handover
    for i in range(turns_count):
        turn_start = current
        turn_end = current + timedelta(days=turn_days)
        turn_times.append((turn_start, turn_end))
        current = turn_end
    
    # Plan turns
    rota = [None] * turns_count
    queue = list(people)
    
    for turn_idx in range(turns_count):
        turn_start, turn_end = turn_times[turn_idx]
        
        # Find first person in queue who can take this turn
        found = False
        for queue_idx, person in enumerate(queue):
            # Check if person is free
            is_free = True
            if person in days_off_set:
                for day_off in days_off_set[person]:
                    day_start = datetime.combine(day_off, datetime.min.time())
                    day_end = day_start + timedelta(days=1)
                    # Check if turn overlaps with day off
                    if turn_start < day_end and turn_end > day_start:
                        is_free = False
                        break
            
            # Check if previous turn wasn't this person
            if is_free and (turn_idx == 0 or rota[turn_idx - 1] != person):
                # Assign turn
                rota[turn_idx] = person
                # Move person to back of queue
                queue.pop(queue_idx)
                queue.append(person)
                found = True
                break
        
        if not found:
            rota[turn_idx] = None
    
    # Apply swaps
    for swap_pair in swaps:
        turn1_idx, turn2_idx = swap_pair[0] - 1, swap_pair[1] - 1
        person1 = rota[turn1_idx]
        person2 = rota[turn2_idx]
        
        # Check if swap is valid
        valid = True
        
        # Check person1 can take turn2
        if person1 is not None:
            turn_start, turn_end = turn_times[turn2_idx]
            if person1 in days_off_set:
                for day_off in days_off_set[person1]:
                    day_start = datetime.combine(day_off, datetime.min.time())
                    day_end = day_start + timedelta(days=1)
                    if turn_start < day_end and turn_end > day_start:
                        valid = False
                        break
        
        # Check person2 can take turn1
        if valid and person2 is not None:
            turn_start, turn_end = turn_times[turn1_idx]
            if person2 in days_off_set:
                for day_off in days_off_set[person2]:
                    day_start = datetime.combine(day_off, datetime.min.time())
                    day_end = day_start + timedelta(days=1)
                    if turn_start < day_end and turn_end > day_start:
                        valid = False
                        break
        
        if valid:
            rota[turn1_idx], rota[turn2_idx] = person2, person1
    
    # Build on-call schedule with covers
    schedule = []
    for turn_idx in range(turns_count):
        turn_start, turn_end = turn_times[turn_idx]
        on_call = rota[turn_idx]
        schedule.append({"start": turn_start, "end": turn_end, "person": on_call})
    
    # Apply covers
    for cover in covers:
        cover_person = cover["person"]
        cover_start = datetime.fromisoformat(cover["start"])
        cover_end = datetime.fromisoformat(cover["end"])
        
        for entry in schedule:
            if entry["end"] > cover_start and entry["start"] < cover_end:
                pass  # the covers are applied to each piece below
    
    # Build stretches within report period
    stretches = []
    current_time = report_start
    
    # Collect all time points
    time_points = set([report_start, report_end])
    for entry in schedule:
        if entry["start"] < report_end and entry["end"] > report_start:
            if entry["start"] > report_start:
                time_points.add(entry["start"])
            if entry["end"] < report_end:
                time_points.add(entry["end"])
    
    for cover in covers:
        cover_start = datetime.fromisoformat(cover["start"])
        cover_end = datetime.fromisoformat(cover["end"])
        if cover_start < report_end and cover_start > report_start:
            time_points.add(cover_start)
        if cover_end < report_end and cover_end > report_start:
            time_points.add(cover_end)
    
    time_points = sorted(time_points)
    
    for i in range(len(time_points) - 1):
        segment_start = time_points[i]
        segment_end = time_points[i + 1]
        
        # Find who is on call during this segment
        on_call_person = None
        for entry in schedule:
            if entry["start"] <= segment_start and entry["end"] > segment_start:
                on_call_person = entry["person"]
                break
        
        # Check covers
        for cover in covers:
            cover_start = datetime.fromisoformat(cover["start"])
            cover_end = datetime.fromisoformat(cover["end"])
            if cover_start <= segment_start and cover_end > segment_start:
                on_call_person = cover["person"]
        
        if not stretches or stretches[-1]["person"] != on_call_person:
            stretches.append({"start": segment_start, "end": segment_end, "person": on_call_person})
        else:
            stretches[-1]["end"] = segment_end
    
    # Calculate points
    points_map = {person: 0 for person in people}
    
    for stretch in stretches:
        if stretch["person"] is None:
            continue
        
        person = stretch["person"]
        start = stretch["start"]
        end = stretch["end"]
        
        # Calculate hours and weekend hours
        total_hours = 0
        current = start
        
        while current < end:
            next_day_start = datetime.combine(current.date() + timedelta(days=1), datetime.min.time())
            segment_end = min(end, next_day_start)
            
            day_hours = (segment_end - current).total_seconds() / 3600
            
            # Check if this day is weekend
            day_of_week = current.date().weekday()
            if day_of_week >= 5:  # Saturday = 5, Sunday = 6
                total_hours += day_hours * 2
            else:
                total_hours += day_hours
            
            current = segment_end
        
        points_map[person] += ceil(total_hours)
    
    # Format output
    stretches_output = []
    for stretch in stretches:
        stretches_output.append({
            "start": stretch["start"].isoformat(timespec="minutes"),
            "end": stretch["end"].isoformat(timespec="minutes"),
            "person": stretch["person"]
        })
    
    points_output = []
    for person in people:
        points_output.append({"person": person, "points": points_map[person]})
    
    # Sort by points descending, then by people order
    points_output.sort(key=lambda x: (-x["points"], people.index(x["person"])))
    
    return {
        "stretches": stretches_output,
        "points": points_output
    }
