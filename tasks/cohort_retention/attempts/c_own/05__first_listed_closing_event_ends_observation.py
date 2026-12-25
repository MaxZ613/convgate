import json
from datetime import datetime, timedelta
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
    
    # Group events by user and filter
    user_events = defaultdict(list)
    for event in events:
        user_id = event["user"]
        if user_id not in users:
            continue
        event_utc = parse_time_to_utc(event["at"])
        user_events[user_id].append({
            "type": event["type"],
            "utc": event_utc
        })
    
    # Process each user
    cohorts = defaultdict(lambda: {"users": set(), "activity": defaultdict(list)})
    
    for user_id, user_info in users.items():
        user_offset = parse_offset(user_info["utc_offset"])
        user_local_tz = timedelta(hours=user_offset[0], minutes=user_offset[1])
        
        events_list = user_events.get(user_id, [])
        
        # Find end of observation
        end_of_observation = observed_until_utc
        for event in events_list:
            if event["type"] in closing_types:
                end_of_observation = min(end_of_observation, event["utc"])
                break
        
        # Filter events before end of observation
        activity_events = [e for e in events_list 
                          if e["type"] in activity_types and e["utc"] < end_of_observation]
        
        if not activity_events:
            continue
        
        # Sort by time and find start
        activity_events.sort(key=lambda e: e["utc"])
        start_time_utc = activity_events[0]["utc"]
        
        # Get user's cohort (calendar week in user's timezone)
        start_time_local = start_time_utc + user_local_tz
        cohort_week = get_sunday_of_week(start_time_local)
        
        cohorts[cohort_week]["users"].add(user_id)
        
        # Store returns (activity events after the first one)
        for event in activity_events[1:]:
            day_num = get_day_number(start_time_utc, event["utc"])
            cohorts[cohort_week]["activity"][day_num].append(user_id)
    
    if not cohorts:
        return []
    
    # Build output
    sorted_cohort_weeks = [min(cohorts)]
    while sorted_cohort_weeks[-1] < max(cohorts):
        sorted_cohort_weeks.append(sorted_cohort_weeks[-1] + timedelta(days=7))
    result = []
    
    for cohort_week in sorted_cohort_weeks:
        cohort_data = cohorts[cohort_week]
        cohort_users = cohort_data["users"]
        
        retention_list = []
        for day_num in days:
            retained_users = set(cohort_data["activity"].get(day_num, []))
            
            # Count observed users
            observed_count = 0
            retained_count = 0
            
            for user_id in cohort_users:
                user_info = users[user_id]
                user_offset = parse_offset(user_info["utc_offset"])
                user_local_tz = timedelta(hours=user_offset[0], minutes=user_offset[1])
                
                # Find start time for this user
                events_list = user_events.get(user_id, [])
                activity_events = [e for e in events_list if e["type"] in activity_types]
                activity_events.sort(key=lambda e: e["utc"])
                start_time_utc = activity_events[0]["utc"]
                
                # Find end of observation for this user
                end_of_observation = observed_until_utc
                for event in events_list:
                    if event["type"] in closing_types:
                        end_of_observation = min(end_of_observation, event["utc"])
                        break
                
                # Check if observed on day N
                day_start = start_time_utc + timedelta(days=day_num)
                day_end = day_start + timedelta(days=1)
                
                if day_end <= end_of_observation:
                    observed_count += 1
                    if user_id in retained_users:
                        retained_count += 1
            
            if observed_count == 0:
                rate = None
            else:
                rate = (retained_count * 10000) // observed_count
            
            retention_list.append({
                "day": day_num,
                "observed": observed_count,
                "retained": retained_count,
                "rate": rate
            })
        
        result.append({
            "week": cohort_week.strftime("%Y-%m-%d"),
            "users": len(cohort_users),
            "retention": retention_list
        })
    
    return result


def parse_time_to_utc(time_str):
    # Format: YYYY-MM-DDTHH:MM:SS+HH:MM or YYYY-MM-DDTHH:MM:SS-HH:MM
    dt_part = time_str[:-6]
    offset_part = time_str[-6:]
    
    dt = datetime.fromisoformat(dt_part)
    offset = parse_offset(offset_part)
    offset_delta = timedelta(hours=offset[0], minutes=offset[1])
    
    utc_time = dt - offset_delta
    return utc_time


def parse_offset(offset_str):
    # Format: +HH:MM or -HH:MM
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return (sign * hours, sign * minutes)


def get_sunday_of_week(dt):
    # Get the Sunday of the week containing dt (in local time)
    # Sunday is 6 in weekday(), so we need to go back (weekday() + 1) % 7 days
    days_since_sunday = (dt.weekday() + 1) % 7
    sunday = dt - timedelta(days=days_since_sunday)
    return sunday.replace(hour=0, minute=0, second=0, microsecond=0)


def get_day_number(start_time_utc, event_time_utc):
    # Calculate which day N this event falls into
    delta = event_time_utc - start_time_utc
    day_num = delta.days
    return day_num
