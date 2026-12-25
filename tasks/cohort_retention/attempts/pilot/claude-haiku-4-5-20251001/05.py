from datetime import datetime, timedelta
from collections import defaultdict

def solve(data):
    observed_until = data["observed_until"]
    activity_types = set(data["activity_types"])
    closing_types = set(data["closing_types"])
    days = data["days"]
    users = {u["id"]: u for u in data["users"]}
    events = data["events"]
    
    # Parse observed_until
    obs_time = parse_time(observed_until)
    
    # Group events by user and process them
    user_data = defaultdict(lambda: {"events": [], "offset": None})
    
    for event in events:
        user_id = event["user"]
        if user_id in users:
            user_data[user_id]["events"].append(event)
            user_data[user_id]["offset"] = users[user_id]["utc_offset"]
    
    # Process each user to find their cohort, start time, and retained days
    cohorts = defaultdict(lambda: {"users": set(), "retention": defaultdict(lambda: {"observed": 0, "retained": 0})})
    
    for user_id, udata in user_data.items():
        offset_str = users[user_id]["utc_offset"]
        offset = parse_offset(offset_str)
        
        # Convert events to UTC
        activity_events = []
        close_time = None
        
        for event in udata["events"]:
            event_time = parse_time(event["at"])
            event_type = event["type"]
            
            # Check if this is a closing event
            if event_type in closing_types:
                if close_time is None or event_time < close_time:
                    close_time = event_time
            
            # Check if this is an activity event
            if event_type in activity_types:
                activity_events.append(event_time)
        
        # Determine observation end
        obs_end = obs_time
        if close_time and close_time < obs_end:
            obs_end = close_time
        
        # Filter activity events that occur before obs_end
        activity_events = [t for t in activity_events if t < obs_end]
        
        if not activity_events:
            continue
        
        # Sort and get start time (earliest activity)
        activity_events.sort()
        start_time = activity_events[0]
        
        # Get cohort (week containing start in user's local timezone)
        cohort_date = get_cohort_date(start_time, offset)
        
        # Determine which days are retained
        for return_time in activity_events[1:]:  # Skip the start itself
            days_elapsed = (return_time - start_time).total_seconds() / 86400.0
            day_num = int(days_elapsed)
            
            if day_num in days:
                cohorts[cohort_date]["retention"][day_num]["retained"] += 1
        
        # Count observed days
        for day_num in days:
            day_start = start_time + timedelta(days=day_num)
            day_end = day_start + timedelta(days=1)
            
            # Check if entire day is before obs_end
            if day_end <= obs_end:
                cohorts[cohort_date]["retention"][day_num]["observed"] += 1
        
        cohorts[cohort_date]["users"].add(user_id)
    
    if not cohorts:
        return []
    
    # Build result
    result = []
    cohort_dates = sorted(cohorts.keys())
    
    for cohort_date in cohort_dates:
        cdata = cohorts[cohort_date]
        num_users = len(cdata["users"])
        
        retention_list = []
        for day_num in days:
            obs_count = cdata["retention"][day_num]["observed"]
            ret_count = cdata["retention"][day_num]["retained"]
            
            if obs_count == 0:
                rate = None
            else:
                rate = (ret_count * 10000) // obs_count
            
            retention_list.append({
                "day": day_num,
                "observed": obs_count,
                "retained": ret_count,
                "rate": rate
            })
        
        result.append({
            "week": cohort_date.strftime("%Y-%m-%d"),
            "users": num_users,
            "retention": retention_list
        })
    
    return result


def parse_time(time_str):
    """Parse ISO 8601 time string with offset and return UTC datetime."""
    # Format: YYYY-MM-DDTHH:MM:SS±HH:MM
    dt_part = time_str[:-6]
    offset_part = time_str[-6:]
    
    dt = datetime.fromisoformat(dt_part)
    offset = parse_offset(offset_part)
    
    # Convert to UTC
    return dt - offset


def parse_offset(offset_str):
    """Parse offset string (±HH:MM) and return as timedelta."""
    sign = 1 if offset_str[0] == '+' else -1
    hours, minutes = map(int, offset_str[1:].split(':'))
    return timedelta(hours=sign * hours, minutes=sign * minutes)


def get_cohort_date(utc_time, offset):
    """Get the Sunday of the cohort week for a UTC time in a user's timezone."""
    # Convert UTC to user's local time
    local_time = utc_time + offset
    
    # Find the Sunday of that week (0 = Monday, 6 = Sunday in weekday())
    # We need Sunday as day 0
    weekday = local_time.weekday()  # 0=Mon, 6=Sun
    days_since_sunday = (weekday + 1) % 7
    
    sunday = local_time - timedelta(days=days_since_sunday)
    
    # Return just the date part as midnight UTC
    return sunday.replace(hour=0, minute=0, second=0, microsecond=0)
