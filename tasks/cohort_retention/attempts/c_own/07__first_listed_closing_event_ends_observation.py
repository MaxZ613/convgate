from datetime import datetime, timedelta
from collections import defaultdict
import json

def solve(data):
    observed_until_str = data["observed_until"]
    activity_types = set(data["activity_types"])
    closing_types = set(data["closing_types"])
    days = data["days"]
    users_data = data["users"]
    events = data["events"]
    
    # Parse observed_until
    observed_until = parse_datetime(observed_until_str)
    
    # Create user map
    user_map = {u["id"]: u["utc_offset"] for u in users_data}
    
    # Group events by user
    user_events = defaultdict(list)
    for event in events:
        user_events[event["user"]].append(event)
    
    # Process each user
    cohorts = defaultdict(lambda: {"users": 0, "activity": defaultdict(lambda: {"observed": 0, "retained": 0})})
    
    for user_id, utc_offset in user_map.items():
        user_utc_offset = parse_offset(utc_offset)
        
        # Get user's events in UTC
        user_utc_events = []
        for event in user_events.get(user_id, []):
            event_utc_time = parse_datetime(event["at"])
            user_utc_events.append((event_utc_time, event["type"]))
        
        # Find end of observation
        end_of_observation = observed_until
        for event_time, event_type in user_utc_events:
            if event_type in closing_types:
                end_of_observation = min(end_of_observation, event_time)
                break
        
        # Filter events before end of observation
        activity_events = [(t, et) for t, et in user_utc_events if t < end_of_observation and et in activity_types]
        
        if not activity_events:
            continue
        
        # Find start (earliest activity event)
        start_utc = min(activity_events, key=lambda x: x[0])[0]
        
        # Convert start to user's local time to find cohort
        start_local = start_utc + timedelta(seconds=user_utc_offset * 3600)
        cohort_week = get_cohort_week(start_local)
        
        cohorts[cohort_week]["users"] += 1
        
        # Check retention for each day
        for day_num in days:
            day_start_utc = start_utc + timedelta(days=day_num)
            day_end_utc = day_start_utc + timedelta(days=1)
            
            # Check if day is observed
            if day_end_utc <= end_of_observation:
                cohorts[cohort_week]["activity"][day_num]["observed"] += 1
                
                # Check if user is retained on this day
                for event_time, _ in sorted(activity_events)[1:]:  # Skip the start event
                    if day_start_utc <= event_time < day_end_utc:
                        cohorts[cohort_week]["activity"][day_num]["retained"] += 1
                        break
    
    if not cohorts:
        return []
    
    # Build result
    min_week = min(cohorts.keys())
    max_week = max(cohorts.keys())
    
    result = []
    current_week = min_week
    while current_week <= max_week:
        week_str = current_week.strftime("%Y-%m-%d")
        cohort_data = cohorts[current_week]
        
        retention = []
        for day_num in days:
            activity = cohort_data["activity"][day_num]
            observed = activity["observed"]
            retained = activity["retained"]
            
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
            "week": week_str,
            "users": cohort_data["users"],
            "retention": retention
        })
        
        current_week += timedelta(weeks=1)
    
    return result

def parse_datetime(dt_str):
    """Parse datetime with offset and return UTC datetime"""
    # Format: YYYY-MM-DDTHH:MM:SS+HH:MM
    dt_part = dt_str[:-6]
    offset_part = dt_str[-6:]
    
    dt = datetime.fromisoformat(dt_part)
    offset = parse_offset(offset_part)
    
    # Convert to UTC
    utc_dt = dt - timedelta(seconds=offset * 3600)
    return utc_dt

def parse_offset(offset_str):
    """Parse offset like +05:30 or -08:00 and return as hours"""
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return sign * (hours + minutes / 60)

def get_cohort_week(local_dt):
    """Get the Sunday of the week containing the given local datetime"""
    # Weekday: 0=Monday, 6=Sunday in Python
    # We want Sunday as start of week
    days_since_sunday = (local_dt.weekday() + 1) % 7
    sunday = local_dt - timedelta(days=days_since_sunday)
    return sunday.replace(hour=0, minute=0, second=0, microsecond=0)
