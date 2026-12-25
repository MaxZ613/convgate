import json
from datetime import datetime, timedelta
from collections import defaultdict

def solve(data):
    observed_until = data["observed_until"]
    activity_types = set(data["activity_types"])
    closing_types = set(data["closing_types"])
    days_to_check = data["days"]
    users = data["users"]
    events = data["events"]
    
    # Parse observed_until
    observed_until_dt = parse_timestamp(observed_until)
    
    # Create user map
    user_map = {u["id"]: u for u in users}
    
    # Group events by user
    events_by_user = defaultdict(list)
    for event in events:
        events_by_user[event["user"]].append(event)
    
    # Process each user
    cohorts = defaultdict(lambda: {"users": 0, "activity_days": defaultdict(lambda: {"observed": 0, "retained": 0})})
    
    for user_id, user_info in user_map.items():
        user_offset = parse_offset(user_info["utc_offset"])
        
        # Get user's events
        user_events = events_by_user.get(user_id, [])
        
        # Find observation end (earliest closing event or observed_until)
        observation_end_utc = observed_until_dt
        for event in user_events:
            if event["type"] in closing_types:
                event_dt_utc = parse_timestamp(event["at"])
                if event_dt_utc < observation_end_utc:
                    observation_end_utc = event_dt_utc
        
        # Filter events before observation end
        valid_events = [e for e in user_events if parse_timestamp(e["at"]) < observation_end_utc]
        
        # Get activity events
        activity_events = [e for e in valid_events if e["type"] in activity_types]
        
        # Skip users with no activity
        if not activity_events:
            continue
        
        # Find start (earliest activity event)
        activity_events_sorted = sorted(activity_events, key=lambda e: parse_timestamp(e["at"]))
        start_dt_utc = parse_timestamp(activity_events_sorted[0]["at"])
        
        # Convert start to user's local time and find cohort week
        start_dt_local = start_dt_utc + user_offset
        cohort_week = get_sunday_of_week(start_dt_local.date())
        
        cohorts[cohort_week]["users"] += 1
        
        # Check each day
        for day_num in days_to_check:
            day_start_utc = start_dt_utc + timedelta(days=day_num)
            day_end_utc = day_start_utc + timedelta(days=1)
            
            # Check if day is observed (whole day before observation end)
            if day_end_utc <= observation_end_utc:
                cohorts[cohort_week]["activity_days"][day_num]["observed"] += 1
                
                # Check if retained (has return event in this day)
                returns = [e for e in activity_events_sorted[1:] if day_start_utc <= parse_timestamp(e["at"]) < day_end_utc]
                if returns:
                    cohorts[cohort_week]["activity_days"][day_num]["retained"] += 1
    
    # Build output
    if not cohorts:
        return []
    
    cohort_dates = sorted(cohorts.keys())
    min_date = cohort_dates[0]
    max_date = cohort_dates[-1]
    
    result = []
    current_date = min_date
    while current_date <= max_date:
        cohort_data = cohorts.get(current_date, {"users": 0, "activity_days": {}})
        
        retention = []
        for day in days_to_check:
            day_data = cohort_data["activity_days"].get(day, {"observed": 0, "retained": 0})
            observed = day_data["observed"]
            retained = day_data["retained"]
            rate = None if observed == 0 else int((retained * 10000) // observed)
            
            retention.append({
                "day": day,
                "observed": observed,
                "retained": retained,
                "rate": rate
            })
        
        result.append({
            "week": current_date.strftime("%Y-%m-%d"),
            "users": cohort_data["users"],
            "retention": retention
        })
        
        current_date += timedelta(days=7)
    
    return result


def parse_offset(offset_str):
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return timedelta(hours=sign * hours, minutes=sign * minutes)


def parse_timestamp(ts_str):
    # Format: YYYY-MM-DDTHH:MM:SS+HH:MM or -HH:MM
    dt_part = ts_str[:-6]
    offset_part = ts_str[-6:]
    
    dt = datetime.fromisoformat(dt_part)
    offset = parse_offset(offset_part)
    
    # Convert to UTC
    return dt - offset


def get_sunday_of_week(date):
    # Returns the Sunday of the week containing this date
    days_since_sunday = date.weekday() + 1  # Monday is 0, so Sunday is -1 or 6
    if days_since_sunday == 7:  # It's Sunday
        return date
    return date - timedelta(days=days_since_sunday)
