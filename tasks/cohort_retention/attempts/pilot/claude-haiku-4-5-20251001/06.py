from datetime import datetime, timedelta, timezone
from collections import defaultdict
import json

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
    for user in users.values():
        user_data[user["id"]] = {
            "utc_offset": user["utc_offset"],
            "events": [],
            "observation_end": observed_until_utc
        }
    
    # Collect and sort events per user
    for event in events:
        user_id = event["user"]
        if user_id in user_data:
            event_utc = parse_time_to_utc(event["at"])
            user_data[user_id]["events"].append({
                "time_utc": event_utc,
                "type": event["type"]
            })
    
    # Process each user to find cohort and retention
    cohort_users = defaultdict(list)  # cohort_date -> list of user data
    
    for user_id, udata in user_data.items():
        offset = parse_offset(udata["utc_offset"])
        events_list = udata["events"]
        
        # Find closing event
        closing_time = None
        for event in events_list:
            if event["type"] in closing_types:
                if closing_time is None or event["time_utc"] < closing_time:
                    closing_time = event["time_utc"]
        
        # Set observation end
        obs_end = udata["observation_end"]
        if closing_time and closing_time < obs_end:
            obs_end = closing_time
        
        # Filter activity events (before observation end)
        activity_events = [e for e in events_list 
                          if e["type"] in activity_types and e["time_utc"] < obs_end]
        
        if not activity_events:
            continue
        
        # Sort by time and find start
        activity_events.sort(key=lambda e: e["time_utc"])
        start_time_utc = activity_events[0]["time_utc"]
        
        # Get start time in user's local timezone
        start_time_local = start_time_utc + offset
        
        # Find cohort (Sunday of that week in user's timezone)
        cohort_date = get_sunday(start_time_local.date())
        
        # Calculate returns (activity events after start)
        returns = [e["time_utc"] for e in activity_events[1:]]
        
        cohort_users[cohort_date].append({
            "start_utc": start_time_utc,
            "obs_end": obs_end,
            "offset": offset,
            "returns": returns
        })
    
    if not cohort_users:
        return []
    
    # Generate report
    min_cohort = min(cohort_users.keys())
    max_cohort = max(cohort_users.keys())
    
    result = []
    current = min_cohort
    
    while current <= max_cohort:
        cohort_str = current.strftime("%Y-%m-%d")
        users_in_cohort = cohort_users.get(current, [])
        num_users = len(users_in_cohort)
        
        retention_data = []
        for day_num in days:
            observed_count = 0
            retained_count = 0
            
            for user in users_in_cohort:
                day_start = user["start_utc"] + timedelta(days=day_num)
                day_end = day_start + timedelta(days=1)
                
                # Check if observed on this day
                if day_end <= user["obs_end"]:
                    observed_count += 1
                    
                    # Check if retained on this day
                    for return_time in user["returns"]:
                        if day_start <= return_time < day_end:
                            retained_count += 1
                            break
            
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
            "week": cohort_str,
            "users": num_users,
            "retention": retention_data
        })
        
        current += timedelta(days=7)
    
    return result

def parse_time_to_utc(time_str):
    """Parse YYYY-MM-DDTHH:MM:SS±HH:MM to UTC datetime"""
    # Find the offset part
    if '+' in time_str:
        dt_part, offset_part = time_str.rsplit('+', 1)
        offset_sign = 1
    else:
        dt_part, offset_part = time_str.rsplit('-', 1)
        offset_sign = -1
    
    dt = datetime.fromisoformat(dt_part)
    offset_hours, offset_minutes = map(int, offset_part.split(':'))
    offset = timedelta(hours=offset_sign * offset_hours, minutes=offset_sign * offset_minutes)
    
    # Convert to UTC (subtract the offset)
    utc_time = dt - offset
    return utc_time

def parse_offset(offset_str):
    """Parse ±HH:MM to timedelta"""
    if offset_str.startswith('+'):
        sign = 1
        offset_str = offset_str[1:]
    else:
        sign = -1
        offset_str = offset_str[1:]
    
    hours, minutes = map(int, offset_str.split(':'))
    return timedelta(hours=sign * hours, minutes=sign * minutes)

def get_sunday(date):
    """Get the Sunday of the week containing date"""
    # weekday() returns 0 for Monday, 6 for Sunday
    days_since_sunday = (date.weekday() + 1) % 7
    sunday = date - timedelta(days=days_since_sunday)
    return sunday
