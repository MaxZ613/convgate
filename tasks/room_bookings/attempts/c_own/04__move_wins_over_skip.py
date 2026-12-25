import json
from datetime import datetime, timedelta
from typing import Any

def solve(data: dict) -> str:
    period_from = datetime.strptime(data["from"], "%Y-%m-%d").date()
    period_to = datetime.strptime(data["to"], "%Y-%m-%d").date()
    closed_dates = {datetime.strptime(d, "%Y-%m-%d").date() for d in data["closed"]}
    
    rooms = {r["name"]: r["gap"] for r in data["rooms"]}
    series_list = data["series"]
    
    # Generate all booking candidates
    candidates = []
    
    for series_idx, series in enumerate(series_list):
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
        
        # Generate dates for this series
        series_dates = []
        
        if repeat == "weekly":
            # Find the Monday of the week containing 'first'
            week_start = first - timedelta(days=first.weekday())
            current_week = week_start
            count = 0
            
            while count < (times or 10000):
                for day_offset in range(7):
                    candidate_date = current_week + timedelta(days=day_offset)
                    weekday = candidate_date.weekday() + 1  # 1-7, Monday-Sunday
                    
                    if weekday in weekdays and candidate_date >= first:
                        if stop and candidate_date >= stop:
                            break
                        series_dates.append(candidate_date)
                        count += 1
                        if times and count >= times:
                            break
                
                if times and count >= times:
                    break
                current_week += timedelta(weeks=every)
                if stop and current_week >= stop:
                    break
        
        else:  # monthly
            current_date = first
            count = 0
            
            while count < (times or 10000):
                if stop and current_date >= stop:
                    break
                
                # Check if month has this day
                try:
                    series_dates.append(current_date)
                    count += 1
                except ValueError:
                    pass
                
                # Move to next month
                month = current_date.month + every
                year = current_date.year + (month - 1) // 12
                month = ((month - 1) % 12) + 1
                
                while year <= 9999:
                    try:
                        current_date = current_date.replace(year=year, month=month)
                        break
                    except ValueError:
                        # Day doesn't exist in this month, skip it
                        month += every
                        year += (month - 1) // 12
                        month = ((month - 1) % 12) + 1
        
        # Create bookings from series dates
        for orig_date in series_dates:
            if orig_date in skip_dates and orig_date not in moves:
                continue
            
            booking_date = orig_date
            booking_start = start_time
            
            if orig_date in moves:
                move = moves[orig_date]
                booking_date = datetime.strptime(move["to_date"], "%Y-%m-%d").date()
                booking_start = move["to_start"]
            
            # Drop if outside period or on closed day
            if booking_date < period_from or booking_date > period_to or booking_date in closed_dates:
                continue
            
            candidates.append({
                "series_id": series_id,
                "room": room,
                "priority": priority,
                "is_moved": orig_date in moves,
                "series_idx": series_idx,
                "orig_date": orig_date,
                "booking_date": booking_date,
                "booking_start": booking_start,
                "minutes": minutes,
            })
    
    # Sort candidates by priority rules
    candidates.sort(key=lambda x: (
        -x["priority"],
        x["is_moved"],
        x["series_idx"],
        x["orig_date"]
    ))
    
    # Grant bookings
    granted = {}  # (room, date, start, end) -> series_id
    results = []
    
    for candidate in candidates:
        series_id = candidate["series_id"]
        room = candidate["room"]
        booking_date = candidate["booking_date"]
        booking_start = candidate["booking_start"]
        minutes = candidate["minutes"]
        
        start_dt = datetime.combine(booking_date, datetime.strptime(booking_start, "%H:%M").time())
        end_dt = start_dt + timedelta(minutes=minutes)
        gap = rooms[room]
        
        # Check for clashes
        blocked_by = None
        for (g_room, g_date, g_start, g_end), g_series in granted.items():
            if g_room != room:
                continue
            
            g_start_dt = datetime.combine(g_date, g_start)
            g_end_dt = datetime.combine(g_date, g_end) if g_end > g_start else datetime.combine(g_date + timedelta(days=1), g_end)
            
            # Check overlap or insufficient gap
            if end_dt + timedelta(minutes=gap) > g_start_dt and start_dt < g_end_dt + timedelta(minutes=gap):
                if blocked_by is None or g_start_dt < datetime.combine(blocked_by[1], blocked_by[2]):
                    blocked_by = (g_room, g_date, g_start, g_series)
        
        granted_flag = blocked_by is None
        if granted_flag:
            granted[(room, booking_date, datetime.strptime(booking_start, "%H:%M").time(), 
                    (datetime.combine(booking_date, datetime.strptime(booking_start, "%H:%M").time()) + timedelta(minutes=minutes)).time())] = series_id
        
        results.append({
            "date": booking_date.strftime("%Y-%m-%d"),
            "start": booking_start,
            "room": room,
            "series": series_id,
            "granted": granted_flag,
            "blocked_by": blocked_by[3] if blocked_by else None,
        })
    
    # Sort output
    results.sort(key=lambda x: (x["date"], x["start"], x["room"]))
    
    return results
