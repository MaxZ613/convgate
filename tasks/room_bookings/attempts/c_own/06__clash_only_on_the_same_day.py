import json
from datetime import datetime, timedelta
from typing import Any

def solve(data: dict[str, Any]) -> list[dict[str, Any]]:
    from_date = datetime.strptime(data["from"], "%Y-%m-%d").date()
    to_date = datetime.strptime(data["to"], "%Y-%m-%d").date()
    closed_dates = {datetime.strptime(d, "%Y-%m-%d").date() for d in data["closed"]}
    
    rooms = {room["name"]: room["gap"] for room in data["rooms"]}
    
    # Generate all booking instances
    bookings = []
    
    for series_idx, series in enumerate(data["series"]):
        series_id = series["id"]
        room_name = series["room"]
        priority = series["priority"]
        first_date = datetime.strptime(series["first"], "%Y-%m-%d").date()
        repeat_type = series["repeat"]
        every = series["every"]
        weekdays = set(series["weekdays"]) if series["weekdays"] else set()
        times = series["times"]
        stop_date = datetime.strptime(series["stop"], "%Y-%m-%d").date() if series["stop"] else None
        start_time = series["start"]
        minutes = series["minutes"]
        skip_dates = {datetime.strptime(d, "%Y-%m-%d").date() for d in series["skip"]}
        moves = {datetime.strptime(m["date"], "%Y-%m-%d").date(): m for m in series["moves"]}
        
        # Generate dates for this series
        series_dates = []
        
        if repeat_type == "weekly":
            current_date = first_date
            # Find the Monday of the week containing first_date
            week_start = current_date - timedelta(days=(current_date.weekday()))
            week_num = 0
            
            while True:
                check_date = week_start + timedelta(weeks=week_num * every)
                
                # Generate all dates in this week that match weekdays
                for wd in weekdays:
                    date_in_week = check_date + timedelta(days=(wd - 1))
                    
                    if date_in_week >= first_date:
                        if stop_date and date_in_week >= stop_date:
                            break
                        series_dates.append(date_in_week)
                
                if stop_date and check_date + timedelta(weeks=every) > stop_date:
                    break
                if len(series_dates) > 0 and times and len(series_dates) >= times:
                    break
                    
                week_num += 1
                if week_num > 1000:  # Safety check
                    break
        
        else:  # monthly
            current_month = first_date
            count = 0
            
            while count < (times or 1000):
                year = current_month.year
                month = current_month.month
                day = first_date.day
                
                try:
                    date_candidate = datetime(year, month, day).date()
                except ValueError:
                    # Day doesn't exist in this month
                    year_offset = (month + every - 1) // 12
                    month = ((month - 1 + every) % 12) + 1
                    current_month = datetime(year + year_offset, month, 1).date()
                    continue
                
                if date_candidate >= first_date:
                    if stop_date and date_candidate >= stop_date:
                        break
                    series_dates.append(date_candidate)
                    count += 1
                
                # Move to next period
                new_month = current_month.month + every
                new_year = current_month.year + (new_month - 1) // 12
                new_month = ((new_month - 1) % 12) + 1
                current_month = datetime(new_year, new_month, 1).date()
        
        # Limit by times
        if times:
            series_dates = series_dates[:times]
        
        # Create booking instances
        for date_idx, booking_date in enumerate(series_dates):
            if booking_date in skip_dates:
                continue
            
            is_moved = booking_date in moves
            actual_date = booking_date
            actual_start = start_time
            
            if is_moved:
                move_info = moves[booking_date]
                actual_date = datetime.strptime(move_info["to_date"], "%Y-%m-%d").date()
                actual_start = move_info["to_start"]
            
            # Check if booking should be dropped
            if actual_date < from_date or actual_date > to_date or actual_date in closed_dates:
                continue
            
            bookings.append({
                "series_id": series_id,
                "room": room_name,
                "priority": priority,
                "series_idx": series_idx,
                "date_idx": date_idx,
                "is_moved": is_moved,
                "actual_date": actual_date,
                "actual_start": actual_start,
                "original_date": booking_date,
                "minutes": minutes,
            })
    
    # Sort bookings for consideration
    bookings.sort(key=lambda b: (
        -b["priority"],
        b["is_moved"],
        b["series_idx"],
        b["original_date"]
    ))
    
    # Grant or refuse bookings
    granted = {}  # (room, date, start_time) -> series_id
    result = []
    
    for booking in bookings:
        series_id = booking["series_id"]
        room = booking["room"]
        actual_date = booking["actual_date"]
        actual_start = booking["actual_start"]
        minutes_len = booking["minutes"]
        
        # Convert time to minutes for easier calculation
        start_h, start_m = map(int, actual_start.split(":"))
        start_mins = start_h * 60 + start_m
        end_mins = start_mins + minutes_len
        
        # Check for clashes
        gap = rooms[room]
        blocked_by = None
        
        for (check_room, check_date, check_start), check_series_id in granted.items():
            if check_room != room:
                continue
            
            check_h, check_m = map(int, check_start.split(":"))
            check_start_mins = check_h * 60 + check_m
            
            # Handle day boundaries
            if check_date == actual_date:
                check_end_mins = check_start_mins + granted[(check_room, check_date, check_start)][1]
                
                # Check if they clash
                if not (end_mins + gap <= check_start_mins or check_end_mins + gap <= start_mins):
                    if blocked_by is None or (check_date, check_start) < earliest:
                        earliest = (check_date, check_start)
                        blocked_by = check_series_id[0]
        
        is_granted = blocked_by is None
        
        if is_granted:
            granted[(room, actual_date, actual_start)] = (series_id, minutes_len)
        
        result.append({
            "date": actual_date.isoformat(),
            "start": actual_start,
            "room": room,
            "series": series_id,
            "granted": is_granted,
            "blocked_by": blocked_by
        })
    
    # Sort output
    result.sort(key=lambda r: (r["date"], r["start"], r["room"]))
    
    return result
