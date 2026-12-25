from datetime import datetime, timedelta
import json

def solve(data):
    calendars = {c["id"]: c for c in data["calendars"]}
    exceptions = {(e["calendar"], e["day"]): e["runs"] for e in data["exceptions"]}
    holidays = set(data["holidays"])
    trips = {t["id"]: t for t in data["trips"]}
    updates = {(u["trip"], u["day"]): u["delay"] for u in data["updates"]}
    
    now_str = data["now"]
    within_minutes = data["within"]
    per_line = data["per_line"]
    
    now_dt = datetime.strptime(now_str, "%Y-%m-%d %H:%M")
    now_date = now_dt.date()
    now_time_minutes = now_dt.hour * 60 + now_dt.minute
    
    def weekday_name(date):
        days = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
        return days[date.weekday()]
    
    def calendar_runs_on(cal_id, service_day):
        cal = calendars[cal_id]
        day_str = service_day.isoformat()
        
        if (cal_id, day_str) in exceptions:
            return exceptions[(cal_id, day_str)]
        
        from_date = datetime.strptime(cal["from"], "%Y-%m-%d").date()
        to_date = datetime.strptime(cal["to"], "%Y-%m-%d").date()
        
        if not (from_date <= service_day <= to_date):
            return False
        
        if day_str in holidays:
            return "sun" in cal["weekdays"]
        
        return weekday_name(service_day) in cal["weekdays"]
    
    def time_to_minutes(time_str):
        h, m = map(int, time_str.split(":"))
        return h * 60 + m
    
    def minutes_to_time(minutes):
        h = (minutes // 60) % 24
        m = minutes % 60
        return f"{h:02d}:{m:02d}"
    
    departures = []
    
    for trip_id, trip in trips.items():
        cal_id = trip["calendar"]
        line = trip["line"]
        first_minutes = time_to_minutes(trip["first"])
        last_minutes = time_to_minutes(trip["last"])
        every_minutes = trip["every"]
        
        service_day = now_date
        
        for offset_days in range(-1, 7):
            check_day = now_date + timedelta(days=offset_days)
            
            if not calendar_runs_on(cal_id, check_day):
                continue
            
            planned_time = first_minutes
            while planned_time <= last_minutes:
                day_str = check_day.isoformat()
                delay = updates.get((trip_id, day_str))
                
                if delay is None:
                    expected_time = planned_time
                    expected_minutes_today = planned_time
                    if planned_time >= 1440:
                        expected_minutes_today = planned_time - 1440
                        expected_date = check_day + timedelta(days=1)
                    else:
                        expected_date = check_day
                else:
                    if delay is None:
                        expected_time = None
                    else:
                        expected_minutes_total = planned_time + delay
                        if expected_minutes_total < 0:
                            expected_minutes_total = 0
                        expected_time = expected_minutes_total
                        if expected_minutes_total >= 1440:
                            expected_minutes_today = expected_minutes_total - 1440
                            expected_date = check_day + timedelta(days=1)
                        else:
                            expected_minutes_today = expected_minutes_total
                            expected_date = check_day
                
                is_cancelled = updates.get((trip_id, day_str)) is None and (trip_id, day_str) in updates
                
                if (trip_id, day_str) in updates:
                    delay_val = updates[(trip_id, day_str)]
                    is_cancelled = delay_val is None
                    if not is_cancelled:
                        expected_time = planned_time + delay_val
                        if expected_time < 0:
                            expected_time = 0
                else:
                    expected_time = planned_time
                
                if is_cancelled:
                    cmp_time = planned_time
                else:
                    cmp_time = expected_time
                
                if check_day == now_date:
                    if cmp_time <= now_time_minutes:
                        planned_time += every_minutes
                        continue
                    if cmp_time > now_time_minutes + within_minutes:
                        break
                else:
                    minutes_from_now = (check_day - now_date).days * 1440 + cmp_time - now_time_minutes
                    if minutes_from_now <= 0 or minutes_from_now > within_minutes:
                        planned_time += every_minutes
                        continue
                
                expected_clock = None if is_cancelled else minutes_to_time(expected_time % 1440)
                planned_clock = minutes_to_time(planned_time % 1440)
                
                departures.append({
                    "trip_id": trip_id,
                    "line": line,
                    "day": check_day.isoformat(),
                    "planned": planned_time,
                    "planned_clock": planned_clock,
                    "expected": expected_time if not is_cancelled else None,
                    "expected_clock": expected_clock,
                    "is_cancelled": is_cancelled,
                    "cmp_time": cmp_time
                })
                
                planned_time += every_minutes
    
    departures.sort(key=lambda x: (datetime.fromisoformat(x["day"]) + timedelta(minutes=x["planned"]), x["line"], x["trip_id"], x["day"]))
    
    board = []
    line_counts = {}
    
    for dep in departures:
        line = dep["line"]
        if not dep["is_cancelled"]:
            if line not in line_counts:
                line_counts[line] = 0
            if line_counts[line] >= per_line:
                continue
            line_counts[line] += 1
        
        board.append({
            "line": dep["line"],
            "trip": dep["trip_id"],
            "day": dep["day"],
            "planned": dep["planned_clock"],
            "expected": dep["expected_clock"]
        })
    
    return board
