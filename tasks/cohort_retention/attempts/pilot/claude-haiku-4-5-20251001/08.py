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
    obs_until_dt = parse_datetime(observed_until)
    
    # Group events by user and process
    user_data = defaultdict(lambda: {"events": [], "offset": None})
    for user_info in data["users"]:
        user_data[user_info["id"]]["offset"] = user_info["utc_offset"]
    
    for event in events:
        user_id = event["user"]
        event_dt = parse_datetime(event["at"])
        user_data[user_id]["events"].append({
            "dt": event_dt,
            "type": event["type"],
            "original": event["at"]
        })
    
    # Process each user
    cohorts = defaultdict(lambda: {"users_set": set(), "activity": defaultdict(lambda: {"observed": 0, "retained": 0})})
    
    for user_id, user_info in user_data.items():
        offset = user_info["offset"]
        offset_td = parse_offset(offset)
        
        # Determine observation end
        obs_end = obs_until_dt
        for event in user_info["events"]:
            if event["type"] in closing_types:
                obs_end = min(obs_end, event["dt"])
        
        # Find activity events (before observation end)
        activity_events = [e for e in user_info["events"] 
                          if e["type"] in activity_types and e["dt"] < obs_end]
        
        if not activity_events:
            continue
        
        # Sort by time, get start (earliest activity)
        activity_events.sort(key=lambda e: e["dt"])
        start_dt = activity_events[0]["dt"]
        
        # Get user's local time for cohort calculation
        user_local_start = start_dt + offset_td
        
        # Find Sunday of that week (in user's local time)
        cohort_sunday = get_week_sunday(user_local_start)
        cohort_key = cohort_sunday.strftime("%Y-%m-%d")
        
        cohorts[cohort_key]["users_set"].add(user_id)
        
        # Check retention for each day
        for day_num in days:
            day_start = start_dt + timedelta(hours=24*day_num)
            day_end = day_start + timedelta(hours=24)
            
            # Check if observed on this day
            if day_end <= obs_end:
                # User is observed on this day
                observed = True
                
                # Check if retained (has activity event in day_num)
                retained = any(e["dt"] >= day_start and e["dt"] < day_end 
                              for e in activity_events[1:])  # Skip first (start)
                
                cohorts[cohort_key]["activity"][day_num]["observed"] += 1
                if retained:
                    cohorts[cohort_key]["activity"][day_num]["retained"] += 1
    
    if not cohorts:
        return []
    
    # Find date range
    cohort_dates = sorted(cohorts.keys())
    min_date = datetime.strptime(cohort_dates[0], "%Y-%m-%d")
    max_date = datetime.strptime(cohort_dates[-1], "%Y-%m-%d")
    
    result = []
    current = min_date
    while current <= max_date:
        cohort_key = current.strftime("%Y-%m-%d")
        
        if cohort_key in cohorts:
            cohort_info = cohorts[cohort_key]
            users_count = len(cohort_info["users_set"])
            retention = []
            
            for day_num in days:
                obs = cohort_info["activity"][day_num]["observed"]
                ret = cohort_info["activity"][day_num]["retained"]
                rate = None if obs == 0 else (ret * 10000) // obs
                
                retention.append({
                    "day": day_num,
                    "observed": obs,
                    "retained": ret,
                    "rate": rate
                })
            
            result.append({
                "week": cohort_key,
                "users": users_count,
                "retention": retention
            })
        else:
            # Empty cohort
            retention = []
            for day_num in days:
                retention.append({
                    "day": day_num,
                    "observed": 0,
                    "retained": 0,
                    "rate": None
                })
            
            result.append({
                "week": cohort_key,
                "users": 0,
                "retention": retention
            })
        
        current += timedelta(days=7)
    
    return result

def parse_datetime(dt_str):
    """Parse YYYY-MM-DDTHH:MM:SS±HH:MM and return UTC datetime"""
    # Find the offset
    if '+' in dt_str[-6:]:
        offset_idx = dt_str.rfind('+')
    else:
        offset_idx = dt_str.rfind('-')
    
    dt_part = dt_str[:offset_idx]
    offset_part = dt_str[offset_idx:]
    
    dt = datetime.fromisoformat(dt_part)
    offset = parse_offset(offset_part)
    
    # Convert to UTC
    utc_dt = dt - offset
    return utc_dt

def parse_offset(offset_str):
    """Parse ±HH:MM offset and return as timedelta"""
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return timedelta(hours=sign*hours, minutes=sign*minutes)

def get_week_sunday(dt):
    """Get the Sunday of the week containing dt"""
    days_since_sunday = dt.weekday() + 1  # Monday=0, Sunday=6
    if days_since_sunday == 7:
        days_since_sunday = 0
    return dt - timedelta(days=days_since_sunday)
