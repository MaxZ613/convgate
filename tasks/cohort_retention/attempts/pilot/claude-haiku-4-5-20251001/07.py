import json
from datetime import datetime, timedelta
from collections import defaultdict

def solve(data):
    observed_until = data["observed_until"]
    activity_types = set(data["activity_types"])
    closing_types = set(data["closing_types"])
    days = data["days"]
    users = {u["id"]: u for u in data["users"]}
    events = data["events"]
    
    # Parse observed_until
    observed_until_utc = parse_time_to_utc(observed_until)
    
    # Group events by user
    user_events = defaultdict(list)
    for event in events:
        user_events[event["user"]].append(event)
    
    # Process each user
    cohort_data = defaultdict(lambda: {"users": set(), "activity": defaultdict(lambda: {"observed": 0, "retained": 0})})
    
    for user_id, user_info in users.items():
        user_offset = parse_offset(user_info["utc_offset"])
        
        # Find observation end
        observation_end_utc = observed_until_utc
        for event in user_events.get(user_id, []):
            if event["type"] in closing_types:
                event_utc = parse_time_to_utc(event["at"])
                if event_utc < observation_end_utc:
                    observation_end_utc = event_utc
        
        # Filter events before observation end
        valid_events = [e for e in user_events.get(user_id, []) if parse_time_to_utc(e["at"]) < observation_end_utc]
        
        # Get activity events
        activity_events = [e for e in valid_events if e["type"] in activity_types]
        
        if not activity_events:
            continue
        
        # Find start (earliest activity event)
        start_event = min(activity_events, key=lambda e: parse_time_to_utc(e["at"]))
        start_utc = parse_time_to_utc(start_event["at"])
        
        # Get start time in user's local time
        start_local = start_utc + user_offset
        
        # Find cohort (Sunday of the week containing start)
        cohort_sunday = get_sunday(start_local)
        cohort_key = cohort_sunday.strftime("%Y-%m-%d")
        
        cohort_data[cohort_key]["users"].add(user_id)
        
        # Find returns (activity events after start)
        returns = [e for e in activity_events if parse_time_to_utc(e["at"]) > start_utc]
        return_times_utc = [parse_time_to_utc(e["at"]) for e in returns]
        
        # Check retention for each day
        for day_num in days:
            day_start_utc = start_utc + timedelta(hours=24*day_num)
            day_end_utc = day_start_utc + timedelta(hours=24)
            
            # Check if day is observed
            if day_end_utc <= observation_end_utc:
                cohort_data[cohort_key]["activity"][day_num]["observed"] += 1
                
                # Check if retained
                if any(day_start_utc <= rt < day_end_utc for rt in return_times_utc):
                    cohort_data[cohort_key]["activity"][day_num]["retained"] += 1
    
    # Build result
    if not cohort_data:
        return []
    
    cohort_keys = sorted(cohort_data.keys())
    min_date = datetime.strptime(cohort_keys[0], "%Y-%m-%d").date()
    max_date = datetime.strptime(cohort_keys[-1], "%Y-%m-%d").date()
    
    result = []
    current = min_date
    while current <= max_date:
        week_key = current.strftime("%Y-%m-%d")
        entry = {
            "week": week_key,
            "users": len(cohort_data[week_key]["users"]),
            "retention": []
        }
        
        for day_num in days:
            stats = cohort_data[week_key]["activity"][day_num]
            observed = stats["observed"]
            retained = stats["retained"]
            rate = None if observed == 0 else int(retained * 10000 // observed)
            
            entry["retention"].append({
                "day": day_num,
                "observed": observed,
                "retained": retained,
                "rate": rate
            })
        
        result.append(entry)
        current += timedelta(days=7)
    
    return result

def parse_time_to_utc(time_str):
    # Format: YYYY-MM-DDTHH:MM:SS+HH:MM
    dt_part = time_str[:-6]
    offset_part = time_str[-6:]
    
    dt = datetime.fromisoformat(dt_part)
    offset = parse_offset(offset_part)
    
    # Convert to UTC
    utc_dt = dt - offset
    return utc_dt

def parse_offset(offset_str):
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return timedelta(hours=sign*hours, minutes=sign*minutes)

def get_sunday(dt):
    # Get the Sunday of the week containing dt
    days_since_sunday = dt.weekday() + 1  # Monday is 0, Sunday is 6
    if days_since_sunday == 7:
        days_since_sunday = 0
    return dt - timedelta(days=days_since_sunday)
