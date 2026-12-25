import json
from datetime import datetime, timedelta
from functools import cmp_to_key

def solve(data):
    from_date = datetime.strptime(data["from"], "%Y-%m-%d").date()
    to_date = datetime.strptime(data["to"], "%Y-%m-%d").date()
    closed_dates = {datetime.strptime(d, "%Y-%m-%d").date() for d in data["closed"]}
    
    rooms = {r["name"]: r["gap"] for r in data["rooms"]}
    series_list = data["series"]
    
    # Generate all booking dates for each series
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
        stop = datetime.strptime(series["stop"], "%Y-%m-%d").date() if series["stop"] else max([to_date] + [datetime.strptime(m["date"], "%Y-%m-%d").date() for m in series["moves"]]) + timedelta(days=1)
        start_time = series["start"]
        minutes = series["minutes"]
        skip_dates = {datetime.strptime(d, "%Y-%m-%d").date() for d in series["skip"]}
        moves_dict = {datetime.strptime(m["date"], "%Y-%m-%d").date(): m for m in series["moves"]}
        
        # Generate dates for this series
        dates = []
        if repeat == "weekly":
            # Find the week containing 'first'
            week_start = first - timedelta(days=first.weekday())
            current_week = week_start
            count = 0
            
            while count < (times or float('inf')):
                for day_offset in range(7):
                    day = current_week + timedelta(days=day_offset)
                    weekday = day.weekday() + 1  # Monday=1, Sunday=7
                    
                    if weekday in weekdays and day >= first:
                        if stop and day >= stop:
                            break
                        dates.append(day)
                        count += 1
                        if count >= (times or float('inf')):
                            break
                
                if stop and current_week + timedelta(days=7) >= stop:
                    break
                if count >= (times or float('inf')):
                    break
                current_week += timedelta(days=7 * every)
        
        elif repeat == "monthly":
            current = first
            count = 0
            
            while count < (times or float('inf')):
                if stop and current >= stop:
                    break
                # Try to get the same day of month
                try:
                    candidate = current.replace(day=first.day)
                    if candidate >= first and (stop is None or candidate < stop):
                        dates.append(candidate)
                        count += 1
                except ValueError:
                    # Day doesn't exist in this month
                    pass
                
                # Move to next period
                month = current.month + every
                year = current.year
                while month > 12:
                    month -= 12
                    year += 1
                current = current.replace(year=year, month=month, day=1)
        
        # Create booking objects
        for date in dates:
            original_date = date
            is_skipped = date in skip_dates
            
            if date in moves_dict:
                move = moves_dict[date]
                date = datetime.strptime(move["to_date"], "%Y-%m-%d").date()
                start_time = move["to_start"]
                is_moved = True
            else:
                is_moved = False
            
            if is_skipped:
                continue
            
            # Check if booking falls within period and not on closed day
            if date < from_date or date > to_date or date in closed_dates:
                continue
            
            bookings.append({
                "series_id": series_id,
                "series_idx": series_idx,
                "room": room,
                "priority": priority,
                "is_moved": is_moved,
                "date": date,
                "original_date": original_date,
                "start": start_time,
                "minutes": minutes,
            })
    
    # Sort bookings according to priority rules
    def compare_bookings(b1, b2):
        # 1. Higher priority first
        if b1["priority"] != b2["priority"]:
            return b2["priority"] - b1["priority"]
        # 2. Not moved before moved
        if b1["is_moved"] != b2["is_moved"]:
            return int(b1["is_moved"]) - int(b2["is_moved"])
        # 3. Series order
        if b1["series_idx"] != b2["series_idx"]:
            return b1["series_idx"] - b2["series_idx"]
        # 4. Original date order
        if b1["original_date"] != b2["original_date"]:
            return (b1["original_date"] - b2["original_date"]).days
        return 0
    
    bookings.sort(key=cmp_to_key(compare_bookings))
    
    # Grant/refuse bookings
    granted = {}  # (room, date, start) -> series_id
    result = []
    
    for booking in bookings:
        series_id = booking["series_id"]
        room = booking["room"]
        date = booking["date"]
        start_str = booking["start"]
        minutes = booking["minutes"]
        
        start_time = datetime.strptime(start_str, "%H:%M").time()
        start_dt = datetime.combine(date, start_time)
        end_dt = start_dt + timedelta(minutes=minutes)
        
        gap = rooms[room]
        
        # Check for clashes
        blocked_by = None
        for (gr, gd, gs), gid in granted.items():
            if gr != room:
                continue
            
            g_start_time = datetime.strptime(gs, "%H:%M").time()
            g_start_dt = datetime.combine(gd, g_start_time)
            # Find the granted booking's duration
            for gb in bookings:
                if gb["series_id"] == gid and gb["date"] == gd and gb["start"] == gs:
                    g_end_dt = g_start_dt + timedelta(minutes=gb["minutes"])
                    break
            
            # Check overlap or gap violation
            if end_dt + timedelta(minutes=gap) > g_start_dt and start_dt < g_end_dt + timedelta(minutes=gap):
                if blocked_by is None or g_start_dt < datetime.combine(blocked_by[0], datetime.strptime(blocked_by[1], "%H:%M").time()):
                    blocked_by = (gd, gs, gid)
        
        is_granted = blocked_by is None
        result.append({
            "date": date.strftime("%Y-%m-%d"),
            "start": start_str,
            "room": room,
            "series": series_id,
            "granted": is_granted,
            "blocked_by": blocked_by[2] if blocked_by else None,
        })
        
        if is_granted:
            granted[(room, date, start_str)] = series_id
    
    # Sort output
    result.sort(key=lambda r: (r["date"], r["start"], r["room"]))
    
    return result
