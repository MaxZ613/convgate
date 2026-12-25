import json
from datetime import datetime, timedelta, timezone
from collections import defaultdict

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
    
    for user_info in data["users"]:
        user_id = user_info["id"]
        user_offset = parse_offset(user_info["utc_offset"])
        user_events = [e for e in events if e["user"] == user_id]
        
        # Determine observation end
        closing_event = None
        for event in user_events:
            event_utc = parse_time_to_utc(event["at"])
            if event["type"] in closing_types:
                if closing_event is None or event_utc < closing_event:
                    closing_event = event_utc
        
        observation_end = min(observed_until_utc, closing_event) if closing_event else observed_until_utc
        
        # Filter activity events (before observation end)
        activity_events = []
        for event in user_events:
            if event["type"] in activity_types:
                event_utc = parse_time_to_utc(event["at"])
                if event_utc < observation_end:
                    activity_events.append((event_utc, event))
        
        if not activity_events:
            continue
        
        # Sort by time and get start
        activity_events.sort(key=lambda x: x[0])
        start_utc = activity_events[0][0]
        
        # Get cohort (week containing start in user's timezone)
        start_local = start_utc + user_offset
        cohort_sunday = get_cohort_sunday(start_local)
        
        # Get returns (activity events after start)
        returns = [(t, e) for t, e in activity_events[1:]]
        
        user_data[user_id] = {
            "cohort_sunday": cohort_sunday,
            "start_utc": start_utc,
            "user_offset": user_offset,
            "observation_end": observation_end,
            "returns": returns
        }
    
    if not user_data:
        return []
    
    # Group by cohort
    cohorts = defaultdict(list)
    for user_id, data_info in user_data.items():
        cohorts[data_info["cohort_sunday"]].append(user_id)
    
    # Build report
    min_cohort = min(cohorts.keys())
    max_cohort = max(cohorts.keys())
    
    result = []
    current = min_cohort
    
    while current <= max_cohort:
        cohort_users = cohorts.get(current, [])
        cohort_entry = {
            "week": current.strftime("%Y-%m-%d"),
            "users": len(cohort_users),
            "retention": []
        }
        
        for day_num in days:
            observed_count = 0
            retained_count = 0
            
            for user_id in cohort_users:
                info = user_data[user_id]
                start = info["start_utc"]
                end_obs = info["observation_end"]
                
                # Day N period
                day_start = start + timedelta(days=day_num)
                day_end = day_start + timedelta(days=1)
                
                # Check if observed on day N
                if day_end <= end_obs:
                    observed_count += 1
                    
                    # Check if retained on day N
                    for return_time, _ in info["returns"]:
                        if day_start <= return_time < day_end:
                            retained_count += 1
                            break
            
            rate = None
            if observed_count > 0:
                rate = (retained_count * 10000) // observed_count
            
            cohort_entry["retention"].append({
                "day": day_num,
                "observed": observed_count,
                "retained": retained_count,
                "rate": rate
            })
        
        result.append(cohort_entry)
        current += timedelta(weeks=1)
    
    return result

def parse_time_to_utc(time_str):
    # Format: YYYY-MM-DDTHH:MM:SS+HH:MM or YYYY-MM-DDTHH:MM:SS-HH:MM
    dt_part = time_str[:-6]
    offset_part = time_str[-6:]
    
    dt = datetime.fromisoformat(dt_part)
    offset = parse_offset(offset_part)
    
    # Convert to UTC
    utc_dt = dt - offset
    return utc_dt

def parse_offset(offset_str):
    # Format: +HH:MM or -HH:MM
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return timedelta(hours=sign * hours, minutes=sign * minutes)

def get_cohort_sunday(dt):
    # Get the Sunday of the week containing dt
    # Sunday is day 6 in isoweekday (1=Monday, 7=Sunday)
    days_since_sunday = (dt.weekday() + 1) % 7
    sunday = dt - timedelta(days=days_since_sunday)
    return sunday.replace(hour=0, minute=0, second=0, microsecond=0)
