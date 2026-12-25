import json
from datetime import datetime, timedelta

def solve(data: dict) -> str:
    from_date = datetime.strptime(data["from"], "%Y-%m-%d").date()
    to_date = datetime.strptime(data["to"], "%Y-%m-%d").date()
    closed_dates = {datetime.strptime(d, "%Y-%m-%d").date() for d in data["closed"]}
    
    rooms = {r["name"]: r["gap"] for r in data["rooms"]}
    
    # Generate all booking candidates
    candidates = []
    
    for series_idx, series in enumerate(data["series"]):
        series_id = series["id"]
        room = series["room"]
        priority = series["priority"]
        first = datetime.strptime(series["first"], "%Y-%m-%d").date()
        repeat = series["repeat"]
        every = series["every"]
        weekdays = set(series["weekdays"])
        times = series["times"]
        stop = datetime.strptime(series["stop"], "%Y-%m-%d").date() if series["stop"] else max([to_date] + [datetime.strptime(m["date"], "%Y-%m-%d").date() for m in series["moves"]]) + timedelta(days=1)
        start_time = series["start"]
        minutes = series["minutes"]
        skip_dates = {datetime.strptime(d, "%Y-%m-%d").date() for d in series["skip"]}
        moves = {datetime.strptime(m["date"], "%Y-%m-%d").date(): m for m in series["moves"]}
        
        # Generate series dates
        series_dates = []
        
        if repeat == "weekly":
            week_start = first - timedelta(days=first.weekday())
            current_week = week_start
            count = 0
            
            while True:
                for day_offset in range(7):
                    current_date = current_week + timedelta(days=day_offset)
                    weekday_num = current_date.weekday() + 1
                    
                    if current_date >= first and weekday_num in weekdays:
                        if stop and current_date >= stop:
                            break
                        series_dates.append(current_date)
                        count += 1
                        if times and count >= times:
                            break
                
                if times and count >= times:
                    break
                if stop and current_week + timedelta(days=7 * every) >= stop:
                    break
                current_week += timedelta(days=7 * every)
        
        else:  # monthly
            current_year = first.year
            current_month = first.month
            day = first.day
            count = 0
            
            while True:
                if stop and datetime(current_year, current_month, 1).date() >= stop:
                    break
                
                try:
                    current_date = datetime(current_year, current_month, day).date()
                    if stop and current_date >= stop:
                        break
                    series_dates.append(current_date)
                    count += 1
                    if times and count >= times:
                        break
                except ValueError:
                    pass
                
                current_month += every
                while current_month > 12:
                    current_month -= 12
                    current_year += 1
        
        # Create bookings
        for date_idx, series_date in enumerate(series_dates):
            if series_date in skip_dates:
                continue
            
            if series_date in moves:
                move = moves[series_date]
                booking_date = datetime.strptime(move["to_date"], "%Y-%m-%d").date()
                booking_start = move["to_start"]
                is_moved = True
            else:
                booking_date = series_date
                booking_start = start_time
                is_moved = False
            
            if booking_date < from_date or booking_date > to_date or booking_date in closed_dates:
                continue
            
            candidates.append({
                "series_id": series_id,
                "room": room,
                "priority": priority,
                "series_idx": series_idx,
                "series_date": series_date,
                "booking_date": booking_date,
                "booking_start": booking_start,
                "minutes": minutes,
                "is_moved": is_moved,
            })
    
    # Sort by consideration order
    candidates.sort(key=lambda c: (
        -c["priority"],
        c["is_moved"],
        c["series_idx"],
        c["series_date"]
    ))
    
    # Process bookings
    granted_bookings = []
    results = []
    
    for idx, candidate in enumerate(candidates):
        series_id = candidate["series_id"]
        room = candidate["room"]
        booking_date = candidate["booking_date"]
        booking_start = candidate["booking_start"]
        minutes = candidate["minutes"]
        series_date = candidate["series_date"]
        
        h, m = map(int, booking_start.split(":"))
        start_min = h * 60 + m
        end_min = start_min + minutes
        
        gap = rooms[room]
        blocked_by = None
        
        for granted in granted_bookings:
            if granted["room"] != room or granted["booking_date"] != booking_date:
                continue
            
            g_start = granted["start_min"]
            g_end = granted["end_min"]
            
            if not (end_min + gap <= g_start or start_min >= g_end + gap):
                if blocked_by is None:
                    blocked_by = granted["series_id"]
                    earliest_date = (granted["booking_date"], granted["start_min"])
                elif (granted["booking_date"], granted["start_min"]) < earliest_date:
                    blocked_by = granted["series_id"]
                    earliest_date = (granted["booking_date"], granted["start_min"])
        
        is_granted = blocked_by is None
        
        if is_granted:
            granted_bookings.append({
                "series_id": series_id,
                "room": room,
                "booking_date": booking_date,
                "series_date": series_date,
                "start_min": start_min,
                "end_min": end_min,
            })
        
        results.append({
            "date": booking_date.isoformat(),
            "start": booking_start,
            "room": room,
            "series": series_id,
            "granted": is_granted,
            "blocked_by": blocked_by,
        })
    
    # Sort output
    results.sort(key=lambda r: (r["date"], r["start"], r["room"]))
    
    return results
