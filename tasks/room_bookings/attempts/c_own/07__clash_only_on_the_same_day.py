import json
from datetime import datetime, timedelta
from typing import Any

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
        first = datetime.strptime(series["first"], "%Y-%m-%d").date()
        repeat = series["repeat"]
        every = series["every"]
        weekdays = set(series["weekdays"])
        times = series["times"]
        stop = datetime.strptime(series["stop"], "%Y-%m-%d").date() if series["stop"] else None
        start_time = series["start"]
        minutes = series["minutes"]
        skip = {datetime.strptime(d, "%Y-%m-%d").date() for d in series["skip"]}
        moves = {datetime.strptime(m["date"], "%Y-%m-%d").date(): m for m in series["moves"]}
        
        # Generate dates for this series
        series_dates = []
        
        if repeat == "weekly":
            # Weekly series
            week_of_first = first.isocalendar()[1]
            year_of_first = first.isocalendar()[0]
            current_date = first
            count = 0
            
            while count < (times or 10000):
                if current_date >= first:
                    weekday = current_date.isoweekday()
                    if weekday in weekdays and (current_date - first + timedelta(days=first.weekday())).days // 7 % every == 0:
                        if stop is None or current_date < stop:
                            series_dates.append(current_date)
                            count += 1
                
                current_date += timedelta(days=1)
                if stop and current_date >= stop:
                    break
                if count >= (times or 10000):
                    break
                # Optimization: don't go too far
                if current_date > to_date + timedelta(days=365):
                    break
        else:  # monthly
            # Monthly series
            current_date = first
            count = 0
            
            while count < (times or 10000):
                if current_date >= first:
                    if stop is None or current_date < stop:
                        series_dates.append(current_date)
                        count += 1
                
                # Move to next month
                month = current_date.month + every
                year = current_date.year
                while month > 12:
                    month -= 12
                    year += 1
                
                day = current_date.day
                while True:
                    try:
                        current_date = current_date.replace(year=year, month=month, day=day)
                        break
                    except ValueError:
                        month += every
                        while month > 12:
                            month -= 12
                            year += 1
                
                if stop and current_date >= stop:
                    break
                if count >= (times or 10000):
                    break
                if current_date > to_date + timedelta(days=365):
                    break
        
        # Create bookings from series dates
        for orig_date in series_dates:
            if orig_date in skip and orig_date in moves:
                continue  # Skipped and moved - skip it
            if orig_date in skip:
                continue  # Skipped
            
            booking_date = orig_date
            booking_start = start_time
            is_moved = False
            
            if orig_date in moves:
                move = moves[orig_date]
                booking_date = datetime.strptime(move["to_date"], "%Y-%m-%d").date()
                booking_start = move["to_start"]
                is_moved = True
            
            # Check if booking should be dropped
            if booking_date < from_date or booking_date > to_date or booking_date in closed_dates:
                continue
            
            candidates.append({
                "series_id": series_id,
                "series_idx": series_idx,
                "orig_date": orig_date,
                "date": booking_date,
                "start": booking_start,
                "minutes": minutes,
                "room": room_name,
                "priority": priority,
                "is_moved": is_moved,
            })
    
    # Sort candidates by priority rules
    def sort_key(c):
        return (
            -c["priority"],  # Higher priority first
            c["is_moved"],   # Not moved before moved
            c["series_idx"],  # Series order
            c["orig_date"],   # Date order (by original date)
        )
    
    candidates.sort(key=sort_key)
    
    # Grant bookings
    granted = {}  # (room, date, start, end) -> series_id
    result = []
    
    for candidate in candidates:
        room = candidate["room"]
        date = candidate["date"]
        start_time_str = candidate["start"]
        minutes = candidate["minutes"]
        series_id = candidate["series_id"]
        
        start_hour, start_min = map(int, start_time_str.split(":"))
        start_minutes_from_midnight = start_hour * 60 + start_min
        end_minutes_from_midnight = start_minutes_from_midnight + minutes
        
        gap = rooms[room]
        
        # Check for clashes
        blocked_by = None
        for (r, d, s, e), blocking_series in granted.items():
            if r != room or d != date:
                continue
            # Check if they overlap or are too close
            if s < end_minutes_from_midnight + gap and e > start_minutes_from_midnight - gap:
                if blocked_by is None or s < blocked_by[2]:
                    blocked_by = (d, s, e, blocking_series)
        
        granted_flag = blocked_by is None
        blocked_by_id = blocked_by[3] if blocked_by else None
        
        if granted_flag:
            granted[(room, date, start_minutes_from_midnight, end_minutes_from_midnight)] = series_id
        
        # Format output
        end_hour = (start_minutes_from_midnight + minutes) // 60
        end_min = (start_minutes_from_midnight + minutes) % 60
        end_time = f"{end_hour:02d}:{end_min:02d}"
        
        result.append({
            "date": date.strftime("%Y-%m-%d"),
            "start": start_time_str,
            "room": room,
            "series": series_id,
            "granted": granted_flag,
            "blocked_by": blocked_by_id,
        })
    
    # Sort output
    result.sort(key=lambda x: (x["date"], x["start"], x["room"]))
    
    return result
