import json
from datetime import datetime, timedelta
from typing import Any

def solve(data: dict) -> str:
    from_date = datetime.strptime(data["from"], "%Y-%m-%d").date()
    to_date = datetime.strptime(data["to"], "%Y-%m-%d").date()
    closed_dates = {datetime.strptime(d, "%Y-%m-%d").date() for d in data["closed"]}
    
    rooms = {r["name"]: r["gap"] for r in data["rooms"]}
    
    # Generate all booking instances
    bookings = []
    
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
        
        # Generate dates for this series
        dates = []
        if repeat == "weekly":
            current = first
            week_start = current - timedelta(days=current.weekday())
            count = 0
            while count < (times or float('inf')):
                if stop and current >= stop:
                    break
                if current >= from_date:
                    if current.weekday() + 1 in weekdays and (current - first + timedelta(days=first.weekday())).days // 7 % every == 0:
                        dates.append(current)
                        count += 1
                current += timedelta(days=1)
                if current.weekday() + 1 in weekdays and current.weekday() == list(weekdays)[0] - 1:
                    if (current - week_start).days >= 7 * every:
                        week_start = current - timedelta(days=current.weekday())
        else:  # monthly
            current = first
            count = 0
            month_offset = 0
            while count < (times or float('inf')):
                year = first.year + (first.month - 1 + month_offset) // 12
                month = (first.month - 1 + month_offset) % 12 + 1
                try:
                    current = current.replace(year=year, month=month)
                except ValueError:
                    month_offset += every
                    continue
                
                if stop and current >= stop:
                    break
                if current >= from_date:
                    dates.append(current)
                    count += 1
                month_offset += every
        
        # Create booking instances
        for date in dates:
            if date in skip_dates and date in moves:
                continue
            if date in skip_dates:
                continue
            
            if date in moves:
                move = moves[date]
                booking_date = datetime.strptime(move["to_date"], "%Y-%m-%d").date()
                booking_start = move["to_start"]
                is_moved = True
            else:
                booking_date = date
                booking_start = start_time
                is_moved = False
            
            if booking_date in closed_dates or booking_date < from_date or booking_date > to_date:
                continue
            
            bookings.append({
                "series_id": series_id,
                "series_idx": series_idx,
                "room": room,
                "priority": priority,
                "date": booking_date,
                "start": booking_start,
                "minutes": minutes,
                "is_moved": is_moved,
                "original_date": date
            })
    
    # Sort bookings for consideration
    bookings.sort(key=lambda b: (-b["priority"], b["is_moved"], b["series_idx"], b["original_date"]))
    
    # Grant bookings
    granted = []
    results = []
    
    for booking in bookings:
        start_dt = datetime.combine(booking["date"], datetime.strptime(booking["start"], "%H:%M").time())
        end_dt = start_dt + timedelta(minutes=booking["minutes"])
        
        gap = rooms[booking["room"]]
        clashes = []
        
        for granted_booking in granted:
            if granted_booking["room"] != booking["room"]:
                continue
            
            g_start = datetime.combine(granted_booking["date"], datetime.strptime(granted_booking["start"], "%H:%M").time())
            g_end = g_start + timedelta(minutes=granted_booking["minutes"])
            
            if end_dt + timedelta(minutes=gap) > g_start and start_dt < g_end + timedelta(minutes=gap):
                clashes.append(granted_booking)
        
        if clashes:
            clashes.sort(key=lambda c: (c["date"], c["start"]))
            blocked_by = clashes[0]["series_id"]
            is_granted = False
        else:
            blocked_by = None
            is_granted = True
            granted.append(booking)
        
        results.append({
            "date": booking["date"].isoformat(),
            "start": booking["start"],
            "room": booking["room"],
            "series": booking["series_id"],
            "granted": is_granted,
            "blocked_by": blocked_by
        })
    
    results.sort(key=lambda r: (r["date"], r["start"], r["room"]))
    
    return results
