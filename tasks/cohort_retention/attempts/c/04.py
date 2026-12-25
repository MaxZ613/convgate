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
    cohorts = defaultdict(lambda: {"users_set": set(), "activity": defaultdict(list)})
    
    for user_id, user_info in users.items():
        user_offset = parse_offset(user_info["utc_offset"])
        
        # Find observation end
        observation_end = observed_until_utc
        
        # Check for closing event
        for event in user_events.get(user_id, []):
            event_utc = parse_time_to_utc(event["at"])
            if event["type"] in closing_types:
                observation_end = min(observation_end, event_utc)
        
        # Get activity events (before observation end)
        activity_events = []
        for event in user_events.get(user_id, []):
            event_utc = parse_time_to_utc(event["at"])
            if event_utc < observation_end and event["type"] in activity_types:
                activity_events.append((event_utc, event))
        
        if not activity_events:
            continue
        
        # Sort by time and get start
        activity_events.sort(key=lambda x: x[0])
        start_utc = activity_events[0][0]
        
        # Convert start to user's local time to find cohort week
        start_local = start_utc + timedelta(seconds=user_offset)
        cohort_week = get_sunday_of_week(start_local)
        cohort_week_str = cohort_week.strftime("%Y-%m-%d")
        
        # Add user to cohort
        cohorts[cohort_week_str]["users_set"].add(user_id)
        
        # Process activity events (excluding first one which is the start)
        for event_utc, event in activity_events[1:]:
            day_num = get_day_number(start_utc, event_utc)
            cohorts[cohort_week_str]["activity"][(user_id, day_num)].append(event_utc)
        
        # Store observation info for later
        cohorts[cohort_week_str][(user_id, "start_utc")] = start_utc
        cohorts[cohort_week_str][(user_id, "observation_end")] = observation_end
    
    if not cohorts:
        return []
    
    # Sort cohort weeks
    sorted_weeks = sorted(cohorts.keys())
    min_week = datetime.strptime(sorted_weeks[0], "%Y-%m-%d")
    max_week = datetime.strptime(sorted_weeks[-1], "%Y-%m-%d")
    
    # Generate all weeks from min to max
    result = []
    current_week = min_week
    while current_week <= max_week:
        week_str = current_week.strftime("%Y-%m-%d")
        cohort_data = cohorts.get(week_str, {"users_set": set(), "activity": {}})
        
        users_in_cohort = cohort_data["users_set"]
        num_users = len(users_in_cohort)
        
        retention_list = []
        for day_num in days:
            observed_count = 0
            retained_count = 0
            
            for user_id in users_in_cohort:
                start_utc = cohort_data.get((user_id, "start_utc"))
                observation_end = cohort_data.get((user_id, "observation_end"))
                
                # Check if user is observed on this day
                day_start = start_utc + timedelta(days=day_num)
                day_end = day_start + timedelta(days=1)
                
                if day_end <= observation_end:
                    observed_count += 1
                    # Check if retained on this day
                    if cohort_data["activity"].get((user_id, day_num)):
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
            "users": num_users,
            "retention": retention_list
        })
        
        current_week += timedelta(days=7)
    
    return result

def parse_time_to_utc(time_str):
    # Format: YYYY-MM-DDTHH:MM:SS+HH:MM or YYYY-MM-DDTHH:MM:SS-HH:MM
    dt_part = time_str[:-6]
    offset_part = time_str[-6:]
    
    dt = datetime.fromisoformat(dt_part)
    offset = parse_offset(offset_part)
    
    # Subtract offset to get UTC
    utc_time = dt - timedelta(seconds=offset)
    return utc_time

def parse_offset(offset_str):
    # Format: +HH:MM or -HH:MM
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return sign * (hours * 3600 + minutes * 60)

def get_sunday_of_week(dt):
    # dt is a datetime object in local time
    # Find the Sunday of the week containing dt
    days_since_sunday = dt.weekday() + 1  # Monday=0, so Sunday=-1 -> 6
    if days_since_sunday == 7:
        days_since_sunday = 0
    sunday = dt - timedelta(days=days_since_sunday)
    return sunday.replace(hour=0, minute=0, second=0, microsecond=0)

def get_day_number(start_utc, event_utc):
    # Return which day (0-indexed) the event falls on
    diff = event_utc - start_utc
    return int(diff.total_seconds() // 86400)
