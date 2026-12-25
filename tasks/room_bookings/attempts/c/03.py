import json
from datetime import datetime, timedelta

def solve(data: dict) -> str:
    from_date = datetime.strptime(data["from"], "%Y-%m-%d").date()
    to_date = datetime.strptime(data["to"], "%Y-%m-%d").date()
    closed_dates = {datetime.strptime(d, "%Y-%m-%d").date() for d in data["closed"]}
    
    rooms = {r["name"]: r["gap"] for r in data["rooms"]}
    
    # Generate all booking dates for each series
    bookings_to_consider = []
    
    for series_idx, series in enumerate(data["series"]):
        series_id = series["id"]
        room = series["room"]
        priority = series["priority"]
        first = datetime.strptime(series["first"], "%Y-%m-%d").date()
        repeat = series["repeat"]
        every = series["every"]
        weekdays = set(series["weekdays"])
        times = series["times"]
        stop = datetime.strptime(series["stop"], "%Y-%m-%d").date() if series["stop"] else None
        start_time = series["start"]
        minutes = series["minutes"]
        skip_dates = {datetime.strptime(d, "%Y-%m-%d").date() for d in series["skip"]}
        moves = {datetime.strptime(m["date"], "%Y-%m-%d").date(): m for m in series["moves"]}
        
        series_dates = []
        
        if repeat == "weekly":
            # Find week of first date
            week_start = first
            while week_start.weekday() != 0:  # Go to Monday
                week_start -= timedelta(days=1)
            
            week_num = 0
            current_week_start = week_start
            count = 0
            
            while count < (times or float('inf')):
                for day_offset in range(7):
                    candidate = current_week_start + timedelta(days=day_offset)
                    weekday = candidate.weekday() + 1  # 1-7 for Mon-Sun
                    
                    if candidate >= first and weekday in weekdays:
                        if stop and candidate >= stop:
                            break
                        series_dates.append(candidate)
                        count += 1
                        if count >= (times or float('inf')):
                            break
                
                if count >= (times or float('inf')) or (stop and current_week_start >= stop):
                    break
                current_week_start += timedelta(weeks=every)
        
        else:  # monthly
            count = 0
            month_offset = 0
            day_of_month = first.day
            
            while count < (times or float('inf')):
                year = first.year + (first.month - 1 + month_offset * every) // 12
                month = (first.month - 1 + month_offset * every) % 12 + 1
                
                try:
                    candidate = datetime(year, month, day_of_month).date()
                    if stop and candidate >= stop:
                        break
                    if candidate >= first:
                        series_dates.append(candidate)
                        count += 1
                except ValueError:
                    pass
                
                month_offset += 1
        
        # Create bookings from series dates
        for orig_date in series_dates:
            if orig_date in skip_dates:
                continue
            
            if orig_date in moves:
                move = moves[orig_date]
                booking_date = datetime.strptime(move["to_date"], "%Y-%m-%d").date()
                booking_time = move["to_start"]
                is_moved = True
            else:
                booking_date = orig_date
                booking_time = start_time
                is_moved = False
            
            # Skip if booking date is closed or outside period
            if booking_date < from_date or booking_date > to_date or booking_date in closed_dates:
                continue
            
            bookings_to_consider.append({
                "series_idx": series_idx,
                "series_id": series_id,
                "room": room,
                "priority": priority,
                "is_moved": is_moved,
                "orig_date": orig_date,
                "date": booking_date,
                "time": booking_time,
                "minutes": minutes,
            })
    
    # Sort bookings by consideration order
    bookings_to_consider.sort(key=lambda b: (
        -b["priority"],
        b["is_moved"],
        b["series_idx"],
        b["orig_date"]
    ))
    
    # Grant bookings
    granted_bookings = []
    result = []
    
    for booking in bookings_to_consider:
        date_str = booking["date"].isoformat()
        time_str = booking["time"]
        room = booking["room"]
        series_id = booking["series_id"]
        
        # Parse times
        start_hour, start_min = map(int, time_str.split(":"))
        start_dt = datetime.combine(booking["date"], datetime.min.time().replace(hour=start_hour, minute=start_min))
        end_dt = start_dt + timedelta(minutes=booking["minutes"])
        
        gap = rooms[room]
        
        # Check for clashes
        blocked_by = None
        earliest_blocker_start = None
        
        for granted_booking in granted_bookings:
            if granted_booking["room"] != room:
                continue
            
            g_start = granted_booking["start_dt"]
            g_end = granted_booking["end_dt"]
            
            # Check if they clash (considering gap)
            if not (end_dt + timedelta(minutes=gap) <= g_start or start_dt >= g_end + timedelta(minutes=gap)):
                if earliest_blocker_start is None or g_start < earliest_blocker_start:
                    blocked_by = granted_booking["series_id"]
                    earliest_blocker_start = g_start
        
        granted_bool = blocked_by is None
        
        if granted_bool:
            granted_bookings.append({
                "series_id": series_id,
                "room": room,
                "start_dt": start_dt,
                "end_dt": end_dt,
            })
        
        result.append({
            "date": date_str,
            "start": time_str,
            "room": room,
            "series": series_id,
            "granted": granted_bool,
            "blocked_by": blocked_by
        })
    
    # Sort output
    result.sort(key=lambda r: (r["date"], r["start"], r["room"]))
    
    return json.dumps(result)
