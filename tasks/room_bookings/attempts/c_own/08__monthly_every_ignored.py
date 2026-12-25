import json
from datetime import datetime, timedelta

def solve(data: dict) -> str:
    from_date = datetime.strptime(data["from"], "%Y-%m-%d").date()
    to_date = datetime.strptime(data["to"], "%Y-%m-%d").date()
    closed_dates = {datetime.strptime(d, "%Y-%m-%d").date() for d in data["closed"]}
    
    rooms = {r["name"]: r["gap"] for r in data["rooms"]}
    series_list = data["series"]
    
    bookings = []
    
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
        
        series_dates = []
        
        if repeat == "weekly":
            first_iso = first.isocalendar()
            first_year, first_week = first_iso[0], first_iso[1]
            
            check_date = first
            week_offset = 0
            
            while len(series_dates) < (times or 10000):
                current_iso = check_date.isocalendar()
                weeks_since_first = (current_iso[0] - first_year) * 52 + (current_iso[1] - first_week)
                
                if weeks_since_first >= 0 and weeks_since_first % every == 0:
                    if check_date.weekday() + 1 in weekdays:
                        if stop is None or check_date < stop:
                            series_dates.append(check_date)
                
                if stop and check_date >= stop:
                    break
                
                check_date += timedelta(days=1)
                if check_date > to_date + timedelta(days=400):
                    break
        
        else:  # monthly
            check_date = first
            count = 0
            
            while count < (times or 10000):
                if check_date.day == first.day:
                    if stop is None or check_date < stop:
                        series_dates.append(check_date)
                        count += 1
                
                if stop and check_date >= stop:
                    break
                
                month_number = check_date.year * 12 + check_date.month  # the next month, counted from 0
                while True:
                    try:
                        check_date = first.replace(year=month_number // 12, month=month_number % 12 + 1)
                        break
                    except ValueError:
                        if month_number >= 120000:
                            raise
                        month_number += 1
                
                if check_date > to_date + timedelta(days=400):
                    break
        
        for series_date in series_dates:
            if series_date in skip_dates:
                continue
            
            is_moved = False
            booking_date = series_date
            booking_start = start_time
            
            if series_date in moves:
                move = moves[series_date]
                booking_date = datetime.strptime(move["to_date"], "%Y-%m-%d").date()
                booking_start = move["to_start"]
                is_moved = True
            
            if booking_date < from_date or booking_date > to_date or booking_date in closed_dates:
                continue
            
            bookings.append({
                "series_id": series_id,
                "room": room,
                "priority": priority,
                "series_idx": series_idx,
                "series_date": series_date,
                "is_moved": is_moved,
                "booking_date": booking_date,
                "start": booking_start,
                "minutes": minutes
            })
    
    bookings.sort(key=lambda b: (
        -b["priority"],
        b["is_moved"],
        b["series_idx"],
        b["series_date"]
    ))
    
    results = []
    granted_bookings = []
    
    for booking in bookings:
        start_dt = datetime.combine(booking["booking_date"], datetime.strptime(booking["start"], "%H:%M").time())
        end_dt = start_dt + timedelta(minutes=booking["minutes"])
        gap = rooms[booking["room"]]
        
        blocked_by = None
        earliest_blocker = None
        
        for granted in granted_bookings:
            if granted["room"] != booking["room"]:
                continue
            
            g_start_dt = datetime.combine(
                datetime.strptime(granted["date"], "%Y-%m-%d").date(),
                datetime.strptime(granted["start"], "%H:%M").time()
            )
            g_end_dt = g_start_dt + timedelta(minutes=granted["minutes"])
            
            if start_dt < g_end_dt + timedelta(minutes=gap) and end_dt + timedelta(minutes=gap) > g_start_dt:
                if earliest_blocker is None or g_start_dt < earliest_blocker:
                    blocked_by = granted["series"]
                    earliest_blocker = g_start_dt
        
        granted = blocked_by is None
        result = {
            "date": booking["booking_date"].strftime("%Y-%m-%d"),
            "start": booking["start"],
            "room": booking["room"],
            "series": booking["series_id"],
            "granted": granted,
            "blocked_by": blocked_by
        }
        results.append(result)
        
        if granted:
            granted_bookings.append({
                "date": result["date"],
                "start": result["start"],
                "room": booking["room"],
                "series": booking["series_id"],
                "minutes": booking["minutes"]
            })
    
    results.sort(key=lambda r: (r["date"], r["start"], r["room"]))
    
    return results
