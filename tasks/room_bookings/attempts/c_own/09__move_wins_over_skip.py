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
            # Find the week containing first
            current = first
            week_start = current - timedelta(days=current.weekday())
            
            # Go back to find the first week
            weeks_back = abs((first - from_date).days) // 7
            for w in range(weeks_back + 100):
                week = week_start + timedelta(weeks=w*every)
                if week > max([to_date, *moves]):
                    break
                for wd in weekdays:
                    day = week + timedelta(days=wd-1)
                    if day >= first and (stop is None or day < stop) and (times is None or len(dates) < times):
                        if first <= day <= max([to_date, *moves]):
                            dates.append(day)
            
            dates.sort()
            if times:
                dates = dates[:times]
        else:  # monthly
            current = first
            count = 0
            while count < (times or 10000):
                if stop and current >= stop:
                    break
                if current >= first and current <= max([to_date, *moves]):
                    if ((current.year - first.year) * 12 + current.month - first.month) % every == 0:
                        dates.append(current)
                        count += 1
                # Move to next month
                month_number = current.year * 12 + current.month  # the next month, counted from 0
                while True:
                    try:
                        current = first.replace(year=month_number // 12, month=month_number % 12 + 1)
                        break
                    except ValueError:
                        if month_number >= 120000:
                            raise
                        month_number += 1
                # Adjust for every
                if (current.month - first.month) % every != 0 or (current.year - first.year) * 12 % every != 0:
                    continue
                # Handle day that doesn't exist in target month
                try:
                    current = current.replace(day=first.day)
                except ValueError:
                    continue
            
            dates.sort()
            if times:
                dates = dates[:times]
        
        # Create booking instances
        for date in dates:
            if date in skip_dates and date not in moves:
                continue
            
            original_date = date
            is_moved = False
            booking_date = date
            booking_start = start_time
            
            if date in moves:
                move = moves[date]
                booking_date = datetime.strptime(move["to_date"], "%Y-%m-%d").date()
                booking_start = move["to_start"]
                is_moved = True
            
            # Check if booking should be dropped
            if booking_date in closed_dates or booking_date < from_date or booking_date > to_date:
                continue
            
            bookings.append({
                "series_id": series_id,
                "room": room,
                "priority": priority,
                "is_moved": is_moved,
                "series_idx": series_idx,
                "original_date": original_date,
                "booking_date": booking_date,
                "booking_start": booking_start,
                "minutes": minutes,
                "granted": False,
                "blocked_by": None,
            })
    
    # Sort bookings by consideration order
    bookings.sort(key=lambda b: (
        -b["priority"],
        b["is_moved"],
        b["series_idx"],
        b["original_date"],
    ))
    
    # Grant bookings
    granted = []
    
    for booking in bookings:
        # Check for clashes
        clash_with = None
        booking_start_dt = datetime.combine(booking["booking_date"], datetime.strptime(booking["booking_start"], "%H:%M").time())
        booking_end_dt = booking_start_dt + timedelta(minutes=booking["minutes"])
        
        for granted_booking in granted:
            if not granted_booking["granted"] or granted_booking["room"] != booking["room"]:
                continue
            
            granted_start_dt = datetime.combine(granted_booking["booking_date"], datetime.strptime(granted_booking["booking_start"], "%H:%M").time())
            granted_end_dt = granted_start_dt + timedelta(minutes=granted_booking["minutes"])
            
            gap = rooms[booking["room"]]
            if booking_start_dt < granted_end_dt + timedelta(minutes=gap) and booking_end_dt + timedelta(minutes=gap) > granted_start_dt:
                if clash_with is None or granted_start_dt < datetime.combine(clash_with["booking_date"], datetime.strptime(clash_with["booking_start"], "%H:%M").time()):
                    clash_with = granted_booking
        
        booking["granted"] = clash_with is None
        booking["blocked_by"] = clash_with["series_id"] if clash_with else None
        granted.append(booking)
    
    # Sort output
    output = []
    for booking in granted:
        output.append({
            "date": booking["booking_date"].strftime("%Y-%m-%d"),
            "start": booking["booking_start"],
            "room": booking["room"],
            "series": booking["series_id"],
            "granted": booking["granted"],
            "blocked_by": booking["blocked_by"],
        })
    
    output.sort(key=lambda x: (x["date"], x["start"], x["room"]))
    
    return output
