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
    observed_until_utc = parse_time(observed_until)
    
    # Group events by user and process
    user_data = defaultdict(lambda: {"events": [], "offset": None})
    
    for user_id, user_info in users.items():
        user_data[user_id]["offset"] = user_info["utc_offset"]
    
    for event in events:
        user_id = event["user"]
        event_utc = parse_time(event["at"])
        user_data[user_id]["events"].append({
            "type": event["type"],
            "time_utc": event_utc
        })
    
    # Build cohorts
    cohorts = defaultdict(lambda: {"users": [], "activity": defaultdict(list)})
    
    for user_id, data_info in user_data.items():
        offset = parse_offset(data_info["offset"])
        events_list = data_info["events"]
        
        # Determine observation end
        obs_end = observed_until_utc
        for event in events_list:
            if event["type"] in closing_types:
                obs_end = min(obs_end, event["time_utc"])
                break
        
        # Filter events before observation end
        valid_events = [e for e in events_list if e["time_utc"] < obs_end]
        
        # Find activity events
        activity_events = [e for e in valid_events if e["type"] in activity_types]
        
        if not activity_events:
            continue
        
        # Sort and get start
        activity_events.sort(key=lambda e: e["time_utc"])
        start_time_utc = activity_events[0]["time_utc"]
        
        # Get cohort week (Sunday) in user's local time
        start_time_local = start_time_utc + offset
        cohort_week = get_cohort_week(start_time_local)
        
        cohorts[cohort_week]["users"].append(user_id)
        
        # Find returns (activity events after start)
        returns = activity_events[1:]
        
        for return_event in returns:
            day_num = get_day_number(start_time_utc, return_event["time_utc"])
            cohorts[cohort_week]["activity"][user_id].append(day_num)
        
        # Store start time for each user in cohort for day calculations
        if "start_times" not in cohorts[cohort_week]:
            cohorts[cohort_week]["start_times"] = {}
        cohorts[cohort_week]["start_times"][user_id] = start_time_utc
        cohorts[cohort_week].setdefault("obs_ends", {})
        cohorts[cohort_week]["obs_ends"][user_id] = obs_end
    
    if not cohorts:
        return []
    
    # Sort cohorts by week
    sorted_weeks = sorted(cohorts.keys())
    min_week = sorted_weeks[0]
    max_week = sorted_weeks[-1]
    
    # Generate all weeks between min and max
    all_weeks = []
    current = min_week
    while current <= max_week:
        all_weeks.append(current)
        current += timedelta(days=7)
    
    result = []
    for week in all_weeks:
        cohort_info = cohorts.get(week, {"users": [], "activity": {}, "start_times": {}, "obs_ends": {}})
        users_list = cohort_info["users"]
        activity = cohort_info["activity"]
        start_times = cohort_info.get("start_times", {})
        obs_ends = cohort_info.get("obs_ends", {})
        
        retention_data = []
        for day_num in days:
            observed_count = 0
            retained_count = 0
            
            for user_id in users_list:
                start_time = start_times.get(user_id)
                obs_end = obs_ends.get(user_id)
                
                if start_time is None or obs_end is None:
                    continue
                
                day_start = start_time + timedelta(hours=24*day_num)
                day_end = day_start + timedelta(hours=24)
                
                # Check if day is observed (fully before obs_end)
                if day_end <= obs_end:
                    observed_count += 1
                    
                    # Check if retained (has return in this day)
                    if day_num in activity.get(user_id, []):
                        retained_count += 1
            
            rate = None
            if observed_count > 0:
                rate = (retained_count * 10000) // observed_count
            
            retention_data.append({
                "day": day_num,
                "observed": observed_count,
                "retained": retained_count,
                "rate": rate
            })
        
        result.append({
            "week": week.strftime("%Y-%m-%d"),
            "users": len(users_list),
            "retention": retention_data
        })
    
    return result

def parse_time(time_str):
    """Parse YYYY-MM-DDTHH:MM:SS±HH:MM and return UTC datetime"""
    # Split time and offset
    if '+' in time_str:
        time_part, offset_part = time_str.rsplit('+', 1)
        sign = 1
    else:
        time_part, offset_part = time_str.rsplit('-', 1)
        sign = -1
    
    dt = datetime.fromisoformat(time_part)
    offset = parse_offset(f"{'+' if sign > 0 else '-'}{offset_part}")
    
    # Convert to UTC
    utc_dt = dt - offset
    return utc_dt

def parse_offset(offset_str):
    """Parse ±HH:MM and return as timedelta"""
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return sign * timedelta(hours=hours, minutes=minutes)

def get_cohort_week(local_time):
    """Get the Sunday of the week containing local_time"""
    # local_time is already in user's timezone
    weekday = local_time.weekday()  # Monday=0, Sunday=6
    days_to_sunday = (weekday + 1) % 7
    sunday = local_time - timedelta(days=days_to_sunday)
    return sunday.replace(hour=0, minute=0, second=0, microsecond=0).date()

def get_day_number(start_time_utc, event_time_utc):
    """Get which day (0-indexed) the event falls on relative to start"""
    delta = event_time_utc - start_time_utc
    day_num = delta.days
    return day_num
