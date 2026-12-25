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
    user_data = defaultdict(lambda: {"activity_events": [], "closing_event": None})
    
    for event in events:
        user_id = event["user"]
        event_time_utc = parse_time_to_utc(event["at"])
        event_type = event["type"]
        
        if event_type in closing_types:
            if user_data[user_id]["closing_event"] is None or event_time_utc < user_data[user_id]["closing_event"]:
                user_data[user_id]["closing_event"] = event_time_utc
        elif event_type in activity_types:
            user_data[user_id]["activity_events"].append(event_time_utc)
    
    # Determine observation end for each user and filter events
    cohorts = defaultdict(lambda: {"users": set(), "user_starts": {}})
    
    for user_id, user_info in users.items():
        obs_end = observed_until_utc
        closing = user_data[user_id]["closing_event"]
        if closing and closing < obs_end:
            obs_end = closing
        
        # Filter activity events that are before observation end
        activity_events = [e for e in user_data[user_id]["activity_events"] if e < obs_end]
        
        if not activity_events:
            continue
        
        # Sort and get start (earliest)
        activity_events.sort()
        start_time_utc = activity_events[0]
        
        # Convert start time to user's local time to determine cohort week
        user_offset = parse_offset(user_info["utc_offset"])
        start_time_local = start_time_utc + user_offset
        
        # Find Sunday of the week containing start_time_local
        week_sunday = get_week_sunday(start_time_local)
        week_key = week_sunday.strftime("%Y-%m-%d")
        
        cohorts[week_key]["users"].add(user_id)
        cohorts[week_key]["user_starts"][user_id] = {
            "start_utc": start_time_utc,
            "obs_end": obs_end,
            "activity_events": activity_events,
            "user_offset": user_offset
        }
    
    if not cohorts:
        return []
    
    # Generate all weeks from min to max
    week_keys = sorted(cohorts.keys())
    min_week = datetime.strptime(week_keys[0], "%Y-%m-%d")
    max_week = datetime.strptime(week_keys[-1], "%Y-%m-%d")
    
    all_weeks = []
    current = min_week
    while current <= max_week:
        all_weeks.append(current.strftime("%Y-%m-%d"))
        current += timedelta(days=7)
    
    result = []
    for week_key in all_weeks:
        if week_key not in cohorts:
            result.append({
                "week": week_key,
                "users": 0,
                "retention": [{"day": d, "observed": 0, "retained": 0, "rate": None} for d in days]
            })
            continue
        
        cohort = cohorts[week_key]
        user_count = len(cohort["users"])
        
        retention_data = []
        for day_num in days:
            observed_count = 0
            retained_count = 0
            
            for user_id in cohort["users"]:
                user_info = cohort["user_starts"][user_id]
                start_utc = user_info["start_utc"]
                obs_end = user_info["obs_end"]
                activity_events = user_info["activity_events"]
                
                # Day N period: [start + N*24h, start + (N+1)*24h)
                day_start = start_utc + timedelta(days=day_num)
                day_end = start_utc + timedelta(days=day_num + 1)
                
                # Check if whole day is observed (day_end <= obs_end)
                if day_end <= obs_end:
                    observed_count += 1
                    # Check if there's a return in this day (activity event in [day_start, day_end) excluding the first event)
                    for event_time in activity_events[1:]:
                        if day_start <= event_time < day_end:
                            retained_count += 1
                            break
            
            if observed_count == 0:
                rate = None
            else:
                rate = int(retained_count * 10000 // observed_count)
            
            retention_data.append({
                "day": day_num,
                "observed": observed_count,
                "retained": retained_count,
                "rate": rate
            })
        
        result.append({
            "week": week_key,
            "users": user_count,
            "retention": retention_data
        })
    
    return result

def parse_offset(offset_str):
    sign = 1 if offset_str[0] == '+' else -1
    parts = offset_str[1:].split(':')
    hours = int(parts[0])
    minutes = int(parts[1])
    return sign * timedelta(hours=hours, minutes=minutes)

def parse_time_to_utc(time_str):
    # Format: YYYY-MM-DDTHH:MM:SS+HH:MM or YYYY-MM-DDTHH:MM:SS-HH:MM
    dt_part = time_str[:-6]
    offset_part = time_str[-6:]
    
    dt = datetime.fromisoformat(dt_part)
    offset = parse_offset(offset_part)
    
    # Convert to UTC
    utc_time = dt - offset
    return utc_time

def get_week_sunday(dt):
    # dt is a datetime in local time
    # Find the Sunday of the week containing dt
    days_since_sunday = (dt.weekday() + 1) % 7
    sunday = dt - timedelta(days=days_since_sunday)
    return sunday.replace(hour=0, minute=0, second=0, microsecond=0)
