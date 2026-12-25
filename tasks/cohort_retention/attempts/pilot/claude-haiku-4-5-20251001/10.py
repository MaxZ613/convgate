from datetime import datetime, timedelta, timezone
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
    
    # Group events by user and find their start and observation end
    user_data = {}
    for user_id in users:
        user_data[user_id] = {
            "start": None,
            "obs_end": obs_until_dt,
            "activity_events": [],
            "all_events": []
        }
    
    # Process events
    for event in events:
        user_id = event["user"]
        if user_id not in users:
            continue
        
        event_dt = parse_datetime(event["at"])
        event_type = event["type"]
        
        user_data[user_id]["all_events"].append((event_dt, event_type))
        
        # Check if this is a closing event
        if event_type in closing_types:
            if user_data[user_id]["obs_end"] > event_dt:
                user_data[user_id]["obs_end"] = event_dt
        
        # Check if this is an activity event
        if event_type in activity_types:
            user_data[user_id]["activity_events"].append((event_dt, event_type))
    
    # Find start for each user (earliest activity event before obs_end)
    cohorts = defaultdict(list)
    
    for user_id, data_entry in user_data.items():
        obs_end = data_entry["obs_end"]
        activity_events = [(dt, et) for dt, et in data_entry["activity_events"] if dt < obs_end]
        
        if not activity_events:
            continue
        
        activity_events.sort()
        start_dt = activity_events[0][0]
        
        # Get user's offset
        user_offset = parse_offset(users[user_id]["utc_offset"])
        
        # Find cohort week (Sunday) in user's local time
        local_start = start_dt + user_offset
        cohort_sunday = get_cohort_sunday(local_start)
        cohort_key = cohort_sunday.strftime("%Y-%m-%d")
        
        cohorts[cohort_key].append({
            "user_id": user_id,
            "start": start_dt,
            "obs_end": obs_end,
            "activity_events": activity_events,
            "user_offset": user_offset
        })
    
    if not cohorts:
        return []
    
    # Generate all cohorts from min to max
    cohort_dates = sorted(cohorts.keys())
    min_date = datetime.strptime(cohort_dates[0], "%Y-%m-%d").date()
    max_date = datetime.strptime(cohort_dates[-1], "%Y-%m-%d").date()
    
    result = []
    current = min_date
    while current <= max_date:
        week_str = current.strftime("%Y-%m-%d")
        
        if week_str in cohorts:
            cohort_users = cohorts[week_str]
            user_count = len(cohort_users)
            retention_data = []
            
            for day_num in days:
                observed_count = 0
                retained_count = 0
                
                for user in cohort_users:
                    # Check if user is observed on day N
                    day_start = user["start"] + timedelta(days=day_num)
                    day_end = day_start + timedelta(days=1)
                    
                    if day_end <= user["obs_end"]:
                        observed_count += 1
                        
                        # Check if user has a return in this day
                        for event_dt, _ in user["activity_events"][1:]:  # Skip start
                            if day_start <= event_dt < day_end:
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
                "week": week_str,
                "users": user_count,
                "retention": retention_data
            })
        else:
            result.append({
                "week": week_str,
                "users": 0,
                "retention": [{"day": d, "observed": 0, "retained": 0, "rate": None} for d in days]
            })
        
        current += timedelta(days=7)
    
    return result

def parse_datetime(dt_str):
    # Format: YYYY-MM-DDTHH:MM:SS+HH:MM or -HH:MM
    dt_part = dt_str[:-6]
    offset_str = dt_str[-6:]
    
    dt = datetime.fromisoformat(dt_part)
    offset = parse_offset(offset_str)
    
    # Convert to UTC
    utc_dt = dt - offset
    return utc_dt

def parse_offset(offset_str):
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return timedelta(hours=sign * hours, minutes=sign * minutes)

def get_cohort_sunday(dt):
    # dt is a datetime in user's local time
    # Find the Sunday of the week containing dt
    days_since_sunday = (dt.weekday() + 1) % 7
    sunday = dt - timedelta(days=days_since_sunday)
    return sunday.replace(hour=0, minute=0, second=0, microsecond=0)
