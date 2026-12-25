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
    obs_until_dt, obs_until_offset = parse_datetime(observed_until)
    obs_until_utc = obs_until_dt - parse_offset(obs_until_offset)
    
    # Build user info
    user_info = {}
    for user in users_list:
        user_info[user["id"]] = {
            "utc_offset": parse_offset(user["utc_offset"]),
            "cohort": None,
            "start_utc": None,
            "observation_end_utc": obs_until_utc,
            "activity_events": []
        }
    
    # Process events
    for event in events:
        user_id = event["user"]
        if user_id not in user_info:
            continue
        
        event_dt, event_offset = parse_datetime(event["at"])
        event_utc = event_dt - parse_offset(event_offset)
        
        # Check if before observation end
        if event_utc >= user_info[user_id]["observation_end_utc"]:
            continue
        
        # Check for closing type
        if event["type"] in closing_types:
            user_info[user_id]["observation_end_utc"] = event_utc
            continue
        
        # Check for activity type
        if event["type"] in activity_types:
            user_info[user_id]["activity_events"].append(event_utc)
    
    # Determine cohorts and filter users
    cohort_users = defaultdict(list)
    
    for user_id, info in user_info.items():
        if not info["activity_events"]:
            continue
        
        # Sort and get start
        info["activity_events"].sort()
        start_utc = info["activity_events"][0]
        info["start_utc"] = start_utc
        
        # Calculate cohort (week containing start in user's timezone)
        user_offset = info["utc_offset"]
        start_user_tz = start_utc + user_offset
        
        # Find Sunday of that week
        week_start = start_user_tz - timedelta(days=start_user_tz.weekday() + 1)
        week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)
        cohort_date = week_start.date()
        
        info["cohort"] = cohort_date
        cohort_users[cohort_date].append(user_id)
    
    if not cohort_users:
        return []
    
    # Build report
    min_cohort = min(cohort_users.keys())
    max_cohort = max(cohort_users.keys())
    
    result = []
    current = min_cohort
    
    while current <= max_cohort:
        week_str = current.isoformat()
        users_in_cohort = cohort_users.get(current, [])
        
        retention_data = []
        
        for day_num in days:
            observed_count = 0
            retained_count = 0
            
            for user_id in users_in_cohort:
                info = user_info[user_id]
                start_utc = info["start_utc"]
                obs_end_utc = info["observation_end_utc"]
                user_offset = info["utc_offset"]
                
                # Day N period
                day_start_utc = start_utc + timedelta(hours=24 * day_num)
                day_end_utc = day_start_utc + timedelta(hours=24)
                
                # Check if observed on day N
                if day_end_utc <= obs_end_utc:
                    observed_count += 1
                    
                    # Check if retained (has return in day N)
                    has_return = any(
                        day_start_utc <= event_utc < day_end_utc
                        for event_utc in info["activity_events"][1:]
                    )
                    if has_return:
                        retained_count += 1
            
            if observed_count == 0:
                rate = None
            else:
                rate = (retained_count * 10000) // observed_count
            
            retention_data.append({
                "day": day_num,
                "observed": observed_count,
                "retained": retained_count,
                "rate": rate
            })
        
        result.append({
            "week": week_str,
            "users": len(users_in_cohort),
            "retention": retention_data
        })
        
        current += timedelta(days=7)
    
    return result


def parse_datetime(dt_str):
    # Format: YYYY-MM-DDTHH:MM:SS+HH:MM or -HH:MM
    dt_part = dt_str[:-6]
    offset_part = dt_str[-6:]
    
    dt = datetime.fromisoformat(dt_part)
    offset = parse_offset(offset_part)
    
    return dt, offset


def parse_offset(offset_str):
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return timedelta(hours=sign * hours, minutes=sign * minutes)
