from datetime import datetime, timedelta
from collections import defaultdict
import json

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
    user_data = {}
    for user_id, user_info in users.items():
        user_data[user_id] = {
            "utc_offset": user_info["utc_offset"],
            "activity_events": [],
            "closing_event": None
        }
    
    for event in events:
        user_id = event["user"]
        event_dt = parse_datetime(event["at"])
        event_type = event["type"]
        
        if event_type in closing_types:
            if user_data[user_id]["closing_event"] is None or event_dt < user_data[user_id]["closing_event"]:
                user_data[user_id]["closing_event"] = event_dt
        elif event_type in activity_types:
            user_data[user_id]["activity_events"].append(event_dt)
    
    # Build cohorts
    cohorts = defaultdict(lambda: {"users": [], "activity_starts": []})
    
    for user_id, data_entry in user_data.items():
        offset = parse_offset(data_entry["utc_offset"])
        activity_events = sorted(data_entry["activity_events"])
        
        if not activity_events:
            continue
        
        start_time = activity_events[0]
        
        # Determine observation end
        obs_end = obs_until_dt
        if data_entry["closing_event"]:
            obs_end = min(obs_end, data_entry["closing_event"])
        
        if start_time >= obs_end:
            continue
        
        # Get cohort week (in user's timezone)
        start_in_user_tz = start_time + offset
        cohort_week = get_sunday_of_week(start_in_user_tz)
        
        cohorts[cohort_week]["users"].append(user_id)
        cohorts[cohort_week]["activity_starts"].append((start_time, activity_events[1:], obs_end, offset))
    
    if not cohorts:
        return []
    
    result = []
    min_week = min(cohorts.keys())
    max_week = max(cohorts.keys())
    
    current_week = min_week
    while current_week <= max_week:
        week_str = current_week.strftime("%Y-%m-%d")
        
        if current_week in cohorts:
            cohort_data = cohorts[current_week]
            user_count = len(cohort_data["users"])
            retention_entries = []
            
            for day_num in days:
                observed_count = 0
                retained_count = 0
                
                for start_time, returns, obs_end, offset in cohort_data["activity_starts"]:
                    day_start = start_time + timedelta(hours=24*day_num)
                    day_end = day_start + timedelta(hours=24)
                    
                    if day_end <= obs_end:
                        observed_count += 1
                        
                        for return_time in returns:
                            if day_start <= return_time < day_end:
                                retained_count += 1
                                break
                
                if observed_count == 0:
                    rate = None
                else:
                    rate = (retained_count * 10000) // observed_count
                
                retention_entries.append({
                    "day": day_num,
                    "observed": observed_count,
                    "retained": retained_count,
                    "rate": rate
                })
            
            result.append({
                "week": week_str,
                "users": user_count,
                "retention": retention_entries
            })
        else:
            result.append({
                "week": week_str,
                "users": 0,
                "retention": [{"day": d, "observed": 0, "retained": 0, "rate": None} for d in days]
            })
        
        current_week += timedelta(weeks=1)
    
    return result

def parse_datetime(dt_str):
    """Parse YYYY-MM-DDTHH:MM:SS±HH:MM to UTC datetime"""
    dt_part, offset_part = dt_str.rsplit('+', 1) if '+' in dt_str else dt_str.rsplit('-', 1)
    if '-' in offset_part:
        offset_part = '-' + offset_part
    
    dt = datetime.fromisoformat(dt_part)
    offset = parse_offset(offset_part)
    
    return dt - offset

def parse_offset(offset_str):
    """Parse ±HH:MM to timedelta"""
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return timedelta(hours=sign*hours, minutes=sign*minutes)

def get_sunday_of_week(dt):
    """Get the Sunday of the week containing dt"""
    days_since_sunday = dt.weekday() + 1
    if days_since_sunday == 7:
        days_since_sunday = 0
    sunday = dt - timedelta(days=days_since_sunday)
    return sunday.replace(hour=0, minute=0, second=0, microsecond=0)
