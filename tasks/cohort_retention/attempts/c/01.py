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
    observed_until_utc = parse_time(observed_until)
    
    # Group events by user and find their start and end of observation
    user_activity = defaultdict(list)  # user_id -> list of (utc_time, type)
    user_first_closing = {}  # user_id -> utc_time of first closing event
    
    for event in events:
        user_id = event["user"]
        event_type = event["type"]
        event_time = parse_time(event["at"])
        
        # Track closing events
        if event_type in closing_types:
            if user_id not in user_first_closing:
                user_first_closing[user_id] = event_time
            else:
                user_first_closing[user_id] = min(user_first_closing[user_id], event_time)
        
        # Track activity events
        if event_type in activity_types:
            user_activity[user_id].append((event_time, event_type))
    
    # Build cohorts
    user_cohorts = {}  # user_id -> (cohort_week_start, start_time_utc, end_observation_utc)
    
    for user_id, user_info in users.items():
        if user_id not in user_activity:
            continue
        
        # Sort activity events by time
        activity_events = sorted(user_activity[user_id], key=lambda x: x[0])
        start_time_utc = activity_events[0][0]
        
        # Determine end of observation
        end_observation = observed_until_utc
        if user_id in user_first_closing:
            end_observation = min(end_observation, user_first_closing[user_id])
        
        # Ignore events at or after end of observation
        activity_events = [(t, ty) for t, ty in activity_events if t < end_observation]
        
        if not activity_events:
            continue
        
        start_time_utc = activity_events[0][0]
        
        # Calculate cohort (week containing start, in user's timezone)
        offset = parse_offset(user_info["utc_offset"])
        start_time_user_tz = start_time_utc + offset
        cohort_week = get_sunday_of_week(start_time_user_tz.date())
        
        user_cohorts[user_id] = (cohort_week, start_time_utc, end_observation, activity_events)
    
    if not user_cohorts:
        return []
    
    # Group users by cohort
    cohort_users = defaultdict(list)
    for user_id, (cohort_week, start_time_utc, end_observation, activity_events) in user_cohorts.items():
        cohort_users[cohort_week].append((user_id, start_time_utc, end_observation, activity_events))
    
    # Find range of cohorts
    min_cohort = min(cohort_users.keys())
    max_cohort = max(cohort_users.keys())
    
    # Generate all weeks in range
    result = []
    current = min_cohort
    while current <= max_cohort:
        week_str = current.strftime("%Y-%m-%d")
        cohort_list = cohort_users.get(current, [])
        
        retention_data = []
        for day in days:
            observed_count = 0
            retained_count = 0
            
            for user_id, start_time_utc, end_observation, activity_events in cohort_list:
                # Check if user is observed on day N
                day_start = start_time_utc + timedelta(days=day)
                day_end = day_start + timedelta(days=1)
                
                # Observed on day N if the whole day lies before end of observation
                if day_end <= end_observation:
                    observed_count += 1
                    
                    # Check if retained (has a return during day N)
                    # A return is an activity event that is not the start
                    for i, (event_time, _) in enumerate(activity_events):
                        if i == 0:  # Skip the start event
                            continue
                        if day_start <= event_time < day_end:
                            retained_count += 1
                            break
            
            rate = None
            if observed_count > 0:
                rate = int((retained_count * 10000) // observed_count)
            
            retention_data.append({
                "day": day,
                "observed": observed_count,
                "retained": retained_count,
                "rate": rate
            })
        
        result.append({
            "week": week_str,
            "users": len(cohort_list),
            "retention": retention_data
        })
        
        current += timedelta(days=7)
    
    return result

def parse_time(time_str):
    """Parse ISO 8601 time with offset and return UTC datetime."""
    # Format: YYYY-MM-DDTHH:MM:SS+HH:MM
    dt_part = time_str[:-6]
    offset_part = time_str[-6:]
    
    dt = datetime.fromisoformat(dt_part)
    offset = parse_offset(offset_part)
    
    # Convert to UTC
    utc_dt = dt - offset
    return utc_dt

def parse_offset(offset_str):
    """Parse offset string like +05:30 or -08:00 and return timedelta."""
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return timedelta(hours=sign * hours, minutes=sign * minutes)

def get_sunday_of_week(date):
    """Get the Sunday of the week containing the given date."""
    # weekday() returns 0 for Monday, 6 for Sunday
    days_since_sunday = (date.weekday() + 1) % 7
    return date - timedelta(days=days_since_sunday)
