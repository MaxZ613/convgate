from datetime import datetime, timedelta
from collections import defaultdict
import json

def solve(data):
    observed_until = data["observed_until"]
    activity_types = set(data["activity_types"])
    closing_types = set(data["closing_types"])
    days = data["days"]
    users_list = data["users"]
    events = data["events"]
    
    # Parse observed_until
    observed_until_dt = parse_time(observed_until)
    
    # Create user map
    user_map = {u["id"]: u for u in users_list}
    
    # Group events by user
    user_events = defaultdict(list)
    for event in events:
        user_events[event["user"]].append(event)
    
    # Process each user
    cohorts = defaultdict(lambda: {"users": set(), "activity": defaultdict(list)})
    
    for user_id, user_info in user_map.items():
        user_offset = parse_offset(user_info["utc_offset"])
        events_for_user = user_events.get(user_id, [])
        
        # Find observation end time
        observation_end = observed_until_dt
        for event in events_for_user:
            event_dt = parse_time(event["at"])
            if event["type"] in closing_types:
                if event_dt < observation_end:
                    observation_end = event_dt
        
        # Find activity events (before observation end)
        activity_events = []
        for event in events_for_user:
            event_dt = parse_time(event["at"])
            if event["type"] in activity_types and event_dt < observation_end:
                activity_events.append((event_dt, event["type"]))
        
        if not activity_events:
            continue
        
        # Sort by time
        activity_events.sort()
        start_time = activity_events[0][0]
        
        # Get cohort week (Sunday) in user's local time
        start_local = start_time + timedelta(seconds=user_offset)
        cohort_sunday = get_sunday(start_local)
        cohort_key = cohort_sunday.strftime("%Y-%m-%d")
        
        # Add user to cohort
        cohorts[cohort_key]["users"].add(user_id)
        
        # Process returns (all activity events except first)
        for event_dt, event_type in activity_events[1:]:
            day_num = get_day_number(start_time, event_dt)
            cohorts[cohort_key]["activity"][(user_id, day_num)].append(event_dt)
        
        # Store observation info for this user
        if "observation_info" not in cohorts[cohort_key]:
            cohorts[cohort_key]["observation_info"] = {}
        cohorts[cohort_key]["observation_info"][user_id] = (start_time, observation_end, user_offset)
    
    if not cohorts:
        return []
    
    # Get all cohort keys and find min/max
    cohort_keys = sorted(cohorts.keys())
    min_date = datetime.strptime(cohort_keys[0], "%Y-%m-%d")
    max_date = datetime.strptime(cohort_keys[-1], "%Y-%m-%d")
    
    # Generate all weeks
    result = []
    current = min_date
    while current <= max_date:
        week_str = current.strftime("%Y-%m-%d")
        
        if week_str in cohorts:
            cohort_data = cohorts[week_str]
            user_ids = cohort_data["users"]
            observation_info = cohort_data["observation_info"]
            
            retention_list = []
            for day_num in days:
                observed_count = 0
                retained_count = 0
                
                for user_id in user_ids:
                    start_time, observation_end, user_offset = observation_info[user_id]
                    day_start = start_time + timedelta(hours=24*day_num)
                    day_end = day_start + timedelta(hours=24)
                    
                    # Check if day is fully observed
                    if day_end <= observation_end:
                        observed_count += 1
                        
                        # Check if retained (has return event on this day)
                        if (user_id, day_num) in cohort_data["activity"]:
                            retained_count += 1
                
                rate = None
                if observed_count > 0:
                    rate = (retained_count * 10000) // observed_count
                
                retention_list.append({
                    "day": day_num,
                    "observed": observed_count,
                    "retained": retained_count,
                    "rate": rate
                })
            
            result.append({
                "week": week_str,
                "users": len(user_ids),
                "retention": retention_list
            })
        else:
            # Empty week
            retention_list = []
            for day_num in days:
                retention_list.append({
                    "day": day_num,
                    "observed": 0,
                    "retained": 0,
                    "rate": None
                })
            
            result.append({
                "week": week_str,
                "users": 0,
                "retention": retention_list
            })
        
        current += timedelta(days=7)
    
    return result

def parse_time(time_str):
    # Format: YYYY-MM-DDTHH:MM:SS+HH:MM or -HH:MM
    dt_part = time_str[:-6]
    offset_part = time_str[-6:]
    
    dt = datetime.fromisoformat(dt_part)
    offset = parse_offset(offset_part)
    
    # Convert to UTC
    return dt - timedelta(seconds=offset)

def parse_offset(offset_str):
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return sign * (hours * 3600 + minutes * 60)

def get_sunday(dt):
    # Get the Sunday of the week containing dt
    days_since_sunday = (dt.weekday() + 1) % 7
    sunday = dt - timedelta(days=days_since_sunday)
    return sunday.replace(hour=0, minute=0, second=0, microsecond=0)

def get_day_number(start_time, event_time):
    delta = event_time - start_time
    return delta.days

