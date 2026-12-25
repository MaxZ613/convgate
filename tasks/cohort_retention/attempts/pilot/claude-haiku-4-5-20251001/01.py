from datetime import datetime, timedelta
from collections import defaultdict
import json

def solve(data):
    observed_until = data["observed_until"]
    activity_types = set(data["activity_types"])
    closing_types = set(data["closing_types"])
    days = data["days"]
    users_data = {u["id"]: u for u in data["users"]}
    events = data["events"]
    
    # Parse observed_until
    obs_until_dt = parse_datetime(observed_until)
    
    # Group events by user and process
    user_events = defaultdict(list)
    for event in events:
        user_id = event["user"]
        event_dt = parse_datetime(event["at"])
        event_type = event["type"]
        user_events[user_id].append((event_dt, event_type))
    
    # Process each user
    cohorts = defaultdict(lambda: {"users": 0, "activity": defaultdict(lambda: {"observed": 0, "retained": 0})})
    user_cohorts = {}
    
    for user_id, user_info in users_data.items():
        utc_offset = parse_offset(user_info["utc_offset"])
        user_local_offset = utc_offset
        
        # Find observation end
        obs_end_utc = obs_until_dt
        
        # Check for closing events
        for event_dt, event_type in user_events[user_id]:
            if event_type in closing_types:
                obs_end_utc = min(obs_end_utc, event_dt)
                break
        
        # Filter activity events (before obs_end, type in activity_types)
        activity_events = []
        for event_dt, event_type in user_events[user_id]:
            if event_type in activity_types and event_dt < obs_end_utc:
                activity_events.append((event_dt, event_type))
        
        if not activity_events:
            continue
        
        # Sort and get start
        activity_events.sort()
        start_dt = activity_events[0][0]
        
        # Convert start to user's local time to find cohort
        start_local = start_dt + timedelta(hours=user_local_offset.total_seconds() / 3600)
        cohort_sunday = get_sunday(start_local.date())
        cohort_key = cohort_sunday.isoformat()
        
        user_cohorts[user_id] = cohort_key
        cohorts[cohort_key]["users"] += 1
        
        # Check each day
        for day_num in days:
            day_start_utc = start_dt + timedelta(days=day_num)
            day_end_utc = day_start_utc + timedelta(days=1)
            
            # Check if observed on this day
            if day_end_utc <= obs_end_utc:
                cohorts[cohort_key]["activity"][day_num]["observed"] += 1
                
                # Check if retained (has return event on this day)
                for event_dt, _ in activity_events[1:]:  # Skip start event
                    if day_start_utc <= event_dt < day_end_utc:
                        cohorts[cohort_key]["activity"][day_num]["retained"] += 1
                        break
    
    if not cohorts:
        return []
    
    # Sort cohorts and fill gaps
    cohort_dates = sorted([datetime.fromisoformat(c).date() for c in cohorts.keys()])
    result = []
    
    current = cohort_dates[0]
    end = cohort_dates[-1]
    
    while current <= end:
        cohort_key = current.isoformat()
        cohort_data = cohorts.get(cohort_key, {"users": 0, "activity": {}})
        
        retention = []
        for day_num in days:
            activity_data = cohort_data["activity"].get(day_num, {"observed": 0, "retained": 0})
            observed = activity_data["observed"]
            retained = activity_data["retained"]
            
            if observed == 0:
                rate = None
            else:
                rate = int((retained * 10000) // observed)
            
            retention.append({
                "day": day_num,
                "observed": observed,
                "retained": retained,
                "rate": rate
            })
        
        result.append({
            "week": cohort_key,
            "users": cohort_data["users"],
            "retention": retention
        })
        
        current += timedelta(days=7)
    
    return result

def parse_datetime(dt_str):
    """Parse ISO 8601 datetime with offset and return UTC datetime"""
    # Format: YYYY-MM-DDTHH:MM:SS±HH:MM
    dt_part = dt_str[:-6]
    offset_str = dt_str[-6:]
    
    dt = datetime.fromisoformat(dt_part)
    offset = parse_offset(offset_str)
    
    # Convert to UTC
    utc_dt = dt - timedelta(hours=offset.total_seconds() / 3600)
    return utc_dt

def parse_offset(offset_str):
    """Parse offset string ±HH:MM and return as timedelta"""
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return sign * (hours + minutes / 60)

def get_sunday(date_obj):
    """Get the Sunday of the week containing the given date"""
    days_since_sunday = date_obj.weekday() + 1  # Monday=0, Sunday=6, so Sunday=0 after adjustment
    if days_since_sunday == 7:
        days_since_sunday = 0
    return date_obj - timedelta(days=days_since_sunday)
