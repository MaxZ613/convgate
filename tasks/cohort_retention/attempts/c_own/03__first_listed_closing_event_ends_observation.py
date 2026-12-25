from datetime import datetime, timedelta
from collections import defaultdict
import json

def solve(data):
    observed_until = data["observed_until"]
    activity_types = set(data["activity_types"])
    closing_types = set(data["closing_types"])
    days = data["days"]
    users = data["users"]
    events = data["events"]
    
    # Parse observed_until
    obs_until_dt = parse_datetime(observed_until)
    
    # Create user map
    user_map = {u["id"]: u for u in users}
    
    # Process users and their events
    user_data = {}  # user_id -> {start_time, cohort_week, activity_events, end_of_obs}
    
    for user in users:
        user_id = user["id"]
        user_offset = parse_offset(user["utc_offset"])
        
        # Get all events for this user
        user_events = [e for e in events if e["user"] == user_id]
        
        # Parse and convert events to UTC
        parsed_events = []
        for event in user_events:
            event_dt = parse_datetime(event["at"])
            parsed_events.append({
                "type": event["type"],
                "time_utc": event_dt
            })
        
        # Find end of observation (earliest closing event or observed_until)
        end_of_obs = obs_until_dt
        for event in parsed_events:
            if event["type"] in closing_types:
                end_of_obs = min(end_of_obs, event["time_utc"])
                break
        
        # Filter events before end of observation
        valid_events = [e for e in parsed_events if e["time_utc"] < end_of_obs]
        
        # Find activity events
        activity_events = [e for e in valid_events if e["type"] in activity_types]
        
        if not activity_events:
            continue
        
        # Sort by time and get start
        activity_events.sort(key=lambda e: e["time_utc"])
        start_time_utc = activity_events[0]["time_utc"]
        
        # Convert start time to user's local time
        start_time_local = start_time_utc + user_offset
        
        # Get cohort week (Sunday of the week)
        cohort_week = get_sunday(start_time_local)
        
        user_data[user_id] = {
            "start_time_utc": start_time_utc,
            "start_time_local": start_time_local,
            "cohort_week": cohort_week,
            "activity_events": activity_events,
            "end_of_obs": end_of_obs,
            "user_offset": user_offset
        }
    
    if not user_data:
        return []
    
    # Group by cohort
    cohorts = defaultdict(list)
    for user_id, data in user_data.items():
        cohorts[data["cohort_week"]].append(user_id)
    
    # Get all cohort weeks in range
    min_week = min(cohorts.keys())
    max_week = max(cohorts.keys())
    
    all_weeks = []
    current = min_week
    while current <= max_week:
        all_weeks.append(current)
        current += timedelta(days=7)
    
    # Build report
    report = []
    for week in all_weeks:
        user_ids = cohorts.get(week, [])
        week_str = week.strftime("%Y-%m-%d")
        
        retention_data = []
        for day_num in days:
            observed_count = 0
            retained_count = 0
            
            for user_id in user_ids:
                ud = user_data[user_id]
                start_utc = ud["start_time_utc"]
                day_start = start_utc + timedelta(hours=24*day_num)
                day_end = day_start + timedelta(hours=24)
                
                # Check if user is observed on this day
                if day_end <= ud["end_of_obs"]:
                    observed_count += 1
                    
                    # Check if user is retained on this day
                    returns = [e for e in ud["activity_events"][1:] if day_start <= e["time_utc"] < day_end]
                    if returns:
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
        
        report.append({
            "week": week_str,
            "users": len(user_ids),
            "retention": retention_data
        })
    
    return report


def parse_datetime(dt_str):
    """Parse YYYY-MM-DDTHH:MM:SS±HH:MM and return UTC datetime"""
    # Format: 2023-01-15T10:30:45+02:00
    dt_part, offset_part = dt_str[:-6], dt_str[-6:]
    dt = datetime.fromisoformat(dt_part)
    offset = parse_offset(offset_part)
    utc_dt = dt - offset
    return utc_dt


def parse_offset(offset_str):
    """Parse ±HH:MM offset and return timedelta"""
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return timedelta(hours=sign*hours, minutes=sign*minutes)


def get_sunday(dt):
    """Get the Sunday of the week containing dt"""
    # weekday(): Monday=0, Sunday=6
    days_since_sunday = (dt.weekday() + 1) % 7
    sunday = dt - timedelta(days=days_since_sunday)
    return sunday.replace(hour=0, minute=0, second=0, microsecond=0)
