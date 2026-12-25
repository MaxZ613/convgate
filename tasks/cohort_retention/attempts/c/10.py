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
    observed_until_utc = parse_time_to_utc(observed_until)
    
    # Group events by user and process
    user_data = defaultdict(lambda: {"activity": [], "closing": None})
    
    for event in events:
        user_id = event["user"]
        event_time_utc = parse_time_to_utc(event["at"])
        event_type = event["type"]
        
        if event_type in closing_types:
            if user_data[user_id]["closing"] is None or event_time_utc < user_data[user_id]["closing"]:
                user_data[user_id]["closing"] = event_time_utc
        elif event_type in activity_types:
            user_data[user_id]["activity"].append(event_time_utc)
    
    # Sort activity events for each user
    for uid in user_data:
        user_data[uid]["activity"].sort()
    
    # Build cohorts
    cohorts = defaultdict(lambda: {"users": set(), "starts": {}})
    
    for user_id, user_info in users.items():
        activities = user_data[user_id]["activity"]
        
        # Skip users without activity
        if not activities:
            continue
        
        start_time_utc = activities[0]
        
        # Determine observation end
        closing_time = user_data[user_id]["closing"]
        if closing_time is not None and closing_time < observed_until_utc:
            obs_end = closing_time
        else:
            obs_end = observed_until_utc
        
        # Skip if start is at or after observation end
        if start_time_utc >= obs_end:
            continue
        
        # Get user's offset
        offset_str = user_info["utc_offset"]
        user_offset = parse_offset(offset_str)
        
        # Convert start time to user's local time to find cohort
        start_local = start_time_utc + timedelta(hours=user_offset)
        cohort_sunday = get_sunday_of_week(start_local)
        cohort_key = cohort_sunday.strftime("%Y-%m-%d")
        
        cohorts[cohort_key]["users"].add(user_id)
        cohorts[cohort_key]["starts"][user_id] = {
            "start_utc": start_time_utc,
            "obs_end": obs_end,
            "offset": user_offset,
            "activity": activities[1:]  # All except first (which is start)
        }
    
    if not cohorts:
        return []
    
    # Sort cohorts chronologically
    sorted_cohort_keys = sorted(cohorts.keys())
    min_key = sorted_cohort_keys[0]
    max_key = sorted_cohort_keys[-1]
    
    # Fill in all weeks between min and max
    min_date = datetime.strptime(min_key, "%Y-%m-%d")
    max_date = datetime.strptime(max_key, "%Y-%m-%d")
    
    all_cohort_keys = []
    current = min_date
    while current <= max_date:
        week_key = current.strftime("%Y-%m-%d")
        all_cohort_keys.append(week_key)
        if week_key not in cohorts:
            cohorts[week_key] = {"users": set(), "starts": {}}
        current += timedelta(days=7)
    
    # Build output
    result = []
    for cohort_key in all_cohort_keys:
        cohort = cohorts[cohort_key]
        num_users = len(cohort["users"])
        
        retention = []
        for day_num in days:
            observed_count = 0
            retained_count = 0
            
            for user_id in cohort["users"]:
                start_data = cohort["starts"][user_id]
                start_utc = start_data["start_utc"]
                obs_end = start_data["obs_end"]
                offset = start_data["offset"]
                activity = start_data["activity"]
                
                # Day N is [start + N*24h, start + (N+1)*24h)
                day_start = start_utc + timedelta(hours=24*day_num)
                day_end = start_utc + timedelta(hours=24*(day_num+1))
                
                # Check if observed on day N
                if day_end <= obs_end:
                    observed_count += 1
                    
                    # Check if retained (has activity in day N)
                    for activity_time in activity:
                        if day_start <= activity_time < day_end:
                            retained_count += 1
                            break
            
            rate = None
            if observed_count > 0:
                rate = (retained_count * 10000) // observed_count
            
            retention.append({
                "day": day_num,
                "observed": observed_count,
                "retained": retained_count,
                "rate": rate
            })
        
        result.append({
            "week": cohort_key,
            "users": num_users,
            "retention": retention
        })
    
    return result

def parse_time_to_utc(time_str):
    # Format: YYYY-MM-DDTHH:MM:SS+HH:MM or YYYY-MM-DDTHH:MM:SS-HH:MM
    dt_part = time_str[:-6]
    offset_part = time_str[-6:]
    
    dt = datetime.fromisoformat(dt_part)
    offset = parse_offset(offset_part)
    
    # UTC time = local time - offset
    utc_dt = dt - timedelta(hours=offset)
    return utc_dt

def parse_offset(offset_str):
    # Format: +HH:MM or -HH:MM
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return sign * (hours + minutes / 60)

def get_sunday_of_week(dt):
    # dt is a datetime in local time
    # Find the Sunday of the week containing dt
    # weekday(): Monday=0, Sunday=6
    days_since_sunday = (dt.weekday() + 1) % 7
    sunday = dt - timedelta(days=days_since_sunday)
    return sunday.replace(hour=0, minute=0, second=0, microsecond=0)
