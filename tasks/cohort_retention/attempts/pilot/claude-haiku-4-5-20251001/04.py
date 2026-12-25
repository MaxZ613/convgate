from datetime import datetime, timedelta, timezone
import json
from collections import defaultdict

def solve(data):
    observed_until_str = data["observed_until"]
    activity_types = set(data["activity_types"])
    closing_types = set(data["closing_types"])
    days = data["days"]
    users = {u["id"]: u for u in data["users"]}
    events = data["events"]
    
    # Parse observed_until
    observed_until_utc = parse_time_to_utc(observed_until_str)
    
    # Group events by user and process
    user_data = {}
    
    for event in events:
        user_id = event["user"]
        if user_id not in user_data:
            user_data[user_id] = []
        user_data[user_id].append(event)
    
    # Process each user
    cohorts = defaultdict(lambda: {"users": 0, "activity": defaultdict(list)})
    
    for user_id, user_info in users.items():
        user_offset = parse_offset(user_info["utc_offset"])
        user_events = user_data.get(user_id, [])
        
        # Find observation end
        obs_end_utc = observed_until_utc
        for event in user_events:
            if event["type"] in closing_types:
                event_utc = parse_time_to_utc(event["at"])
                if event_utc < obs_end_utc:
                    obs_end_utc = event_utc
        
        # Filter activity events (before observation end)
        activity_events = [
            e for e in user_events 
            if e["type"] in activity_types and parse_time_to_utc(e["at"]) < obs_end_utc
        ]
        
        if not activity_events:
            continue
        
        # Sort by time and find start
        activity_events.sort(key=lambda e: parse_time_to_utc(e["at"]))
        start_time_utc = parse_time_to_utc(activity_events[0]["at"])
        start_time_user = utc_to_user_time(start_time_utc, user_offset)
        
        # Find cohort (Sunday of the week containing start)
        cohort_sunday = get_sunday(start_time_user)
        cohort_key = cohort_sunday.strftime("%Y-%m-%d")
        
        # Add user to cohort
        cohorts[cohort_key]["users"] += 1
        
        # Process returns (all activity events except the first one)
        for event in activity_events[1:]:
            event_utc = parse_time_to_utc(event["at"])
            day_num = get_day_number(start_time_utc, event_utc)
            cohorts[cohort_key]["activity"][day_num].append(user_id)
        
        # Store info for checking observation
        if "user_info" not in cohorts[cohort_key]:
            cohorts[cohort_key]["user_info"] = {}
        cohorts[cohort_key]["user_info"][user_id] = {
            "start_utc": start_time_utc,
            "obs_end_utc": obs_end_utc
        }
    
    if not cohorts:
        return []
    
    # Sort cohorts by date
    sorted_cohort_keys = sorted(cohorts.keys())
    
    # Fill in missing weeks
    min_date = datetime.strptime(sorted_cohort_keys[0], "%Y-%m-%d").date()
    max_date = datetime.strptime(sorted_cohort_keys[-1], "%Y-%m-%d").date()
    
    result = []
    current_date = min_date
    while current_date <= max_date:
        week_key = current_date.strftime("%Y-%m-%d")
        cohort_info = cohorts.get(week_key, {"users": 0, "activity": {}, "user_info": {}})
        
        retention_list = []
        for day in days:
            observed_count = 0
            retained_count = 0
            
            if cohort_info["users"] > 0:
                for user_id, info in cohort_info["user_info"].items():
                    start_utc = info["start_utc"]
                    obs_end_utc = info["obs_end_utc"]
                    day_start = start_utc + timedelta(hours=24*day)
                    day_end = day_start + timedelta(hours=24)
                    
                    # Check if day is fully observed
                    if day_end <= obs_end_utc:
                        observed_count += 1
                        # Check if retained (has return in this day)
                        if day in cohort_info["activity"] and user_id in cohort_info["activity"][day]:
                            retained_count += 1
            
            if observed_count == 0:
                rate = None
            else:
                rate = (retained_count * 10000) // observed_count
            
            retention_list.append({
                "day": day,
                "observed": observed_count,
                "retained": retained_count,
                "rate": rate
            })
        
        result.append({
            "week": week_key,
            "users": cohort_info["users"],
            "retention": retention_list
        })
        
        current_date += timedelta(days=7)
    
    return result

def parse_time_to_utc(time_str):
    # Format: YYYY-MM-DDTHH:MM:SS+HH:MM or YYYY-MM-DDTHH:MM:SS-HH:MM
    dt_part = time_str[:-6]
    offset_part = time_str[-6:]
    
    dt = datetime.fromisoformat(dt_part)
    offset = parse_offset(offset_part)
    
    # Convert to UTC
    utc_time = dt - offset
    return utc_time

def parse_offset(offset_str):
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return timedelta(hours=sign*hours, minutes=sign*minutes)

def utc_to_user_time(utc_time, user_offset):
    return utc_time + user_offset

def get_sunday(user_time):
    # user_time is a datetime in user's timezone
    date = user_time.date()
    # Find the Sunday of this week (0=Monday, 6=Sunday)
    days_since_sunday = (date.weekday() + 1) % 7
    sunday = date - timedelta(days=days_since_sunday)
    return sunday

def get_day_number(start_utc, event_utc):
    delta = event_utc - start_utc
    return delta.days
