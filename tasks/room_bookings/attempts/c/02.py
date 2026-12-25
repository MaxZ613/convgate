import json
from datetime import datetime, timedelta

def solve(data: dict) -> str:
    from_date = datetime.strptime(data["from"], "%Y-%m-%d").date()
    to_date = datetime.strptime(data["to"], "%Y-%m-%d").date()
    closed_dates = {datetime.strptime(d, "%Y-%m-%d").date() for d in data["closed"]}
    
    rooms = {r["name"]: r["gap"] for r in data["rooms"]}
    series_list = data["series"]
    
    # Generate all booking candidates
    candidates = []
    
    for series_idx, series in enumerate(series_list):
        series_id = series["id"]
        room_name = series["room"]
        priority = series["priority"]
        first_date = datetime.strptime(series["first"], "%Y-%m-%d").date()
        repeat_type = series["repeat"]
        every = series["every"]
        weekdays = set(series["weekdays"]) if series["weekdays"] else set()
        times_limit = series["times"]
        stop_date = datetime.strptime(series["stop"], "%Y-%m-%d").date() if series["stop"] else None
        start_time_str = series["start"]
        minutes = series["minutes"]
        skip_dates = {datetime.strptime(d, "%Y-%m-%d").date() for d in series["skip"]}
        moves_dict = {datetime.strptime(m["date"], "%Y-%m-%d").date(): m for m in series["moves"]}
        
        # Generate series dates
        series_dates = []
        
        if repeat_type == "weekly":
            week_monday = first_date - timedelta(days=(first_date.weekday()))
            current_week_monday = week_monday
            count = 0
            
            while count < (times_limit or 10000):
                for weekday in sorted(weekdays):
                    date = current_week_monday + timedelta(days=weekday - 1)
                    if date >= first_date:
                        if stop_date and date >= stop_date:
                            break
                        series_dates.append(date)
                        count += 1
                        if times_limit and count >= times_limit:
                            break
                if times_limit and count >= times_limit:
                    break
                current_week_monday += timedelta(weeks=every)
                if stop_date and current_week_monday >= stop_date:
                    break
        
        elif repeat_type == "monthly":
            current_year = first_date.year
            current_month = first_date.month
            count = 0
            
            while count < (times_limit or 10000):
                try:
                    current_date = first_date.replace(year=current_year, month=current_month)
                except ValueError:
                    current_year += 1
                    current_month = 1
                    continue
                
                if stop_date and current_date >= stop_date:
                    break
                if current_date >= first_date:
                    series_dates.append(current_date)
                    count += 1
                    if times_limit and count >= times_limit:
                        break
                
                current_month += every
                if current_month > 12:
                    current_year += current_month // 12
                    current_month = current_month % 12
                    if current_month == 0:
                        current_month = 12
                        current_year -= 1
        
        # Create bookings from series dates
        for series_date in series_dates:
            if series_date in skip_dates:
                continue
            
            is_moved = series_date in moves_dict
            if is_moved:
                move = moves_dict[series_date]
                booking_date = datetime.strptime(move["to_date"], "%Y-%m-%d").date()
                booking_start = move["to_start"]
            else:
                booking_date = series_date
                booking_start = start_time_str
            
            # Check if booking should be dropped
            if booking_date in closed_dates or booking_date < from_date or booking_date > to_date:
                continue
            
            candidates.append({
                "series_idx": series_idx,
                "series_id": series_id,
                "room": room_name,
                "priority": priority,
                "is_moved": is_moved,
                "series_date": series_date,
                "booking_date": booking_date,
                "booking_start": booking_start,
                "minutes": minutes,
            })
    
    # Sort candidates according to priority rules
    candidates.sort(key=lambda x: (
        -x["priority"],
        x["is_moved"],
        x["series_idx"],
        x["series_date"]
    ))
    
    # Grant bookings
    granted_by_room = {}  # room -> list of (start_datetime, end_datetime, series_id)
    result = []
    result_map = {}  # (date, start, room) -> index for quick lookup
    
    for candidate in candidates:
        room = candidate["room"]
        series_id = candidate["series_id"]
        booking_date = candidate["booking_date"]
        booking_start = candidate["booking_start"]
        minutes = candidate["minutes"]
        
        start_dt = datetime.combine(booking_date, datetime.strptime(booking_start, "%H:%M").time())
        end_dt = start_dt + timedelta(minutes=minutes)
        gap = rooms[room]
        
        # Check for clashes
        blocked_by = None
        earliest_blocker = None
        
        if room in granted_by_room:
            for granted_start, granted_end, granted_series_id in granted_by_room[room]:
                # Check if they overlap or are too close
                if start_dt < granted_end + timedelta(minutes=gap) and end_dt + timedelta(minutes=gap) > granted_start:
                    if blocked_by is None or granted_start < earliest_blocker:
                        blocked_by = granted_series_id
                        earliest_blocker = granted_start
        
        is_granted = blocked_by is None
        
        if is_granted:
            if room not in granted_by_room:
                granted_by_room[room] = []
            granted_by_room[room].append((start_dt, end_dt, series_id))
        
        result.append({
            "date": booking_date.strftime("%Y-%m-%d"),
            "start": booking_start,
            "room": room,
            "series": series_id,
            "granted": is_granted,
            "blocked_by": blocked_by
        })
    
    # Sort output
    result.sort(key=lambda x: (x["date"], x["start"], x["room"]))
    
    return json.dumps(result)
