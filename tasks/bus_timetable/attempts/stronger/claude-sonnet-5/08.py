from datetime import date, datetime, timedelta

def solve(data):
    calendars = {c["id"]: c for c in data["calendars"]}
    exceptions = {}  # (calendar, day) -> runs
    for e in data["exceptions"]:
        exceptions[(e["calendar"], e["day"])] = e["runs"]
    holidays = set(data["holidays"])
    trips = data["trips"]
    updates = {}  # (trip, day) -> delay or None
    for u in data["updates"]:
        updates[(u["trip"], u["day"])] = u["delay"]
    
    now_dt = datetime.strptime(data["now"], "%Y-%m-%d %H:%M")
    within = data["within"]
    per_line = data["per_line"]
    
    window_end = now_dt + timedelta(minutes=within)
    
    weekday_map = {"mon":0,"tue":1,"wed":2,"thu":3,"fri":4,"sat":5,"sun":6}
    
    def parse_date(s):
        return datetime.strptime(s, "%Y-%m-%d").date()
    
    def calendar_runs(cal_id, day_str, day_obj):
        key = (cal_id, day_str)
        if key in exceptions:
            return exceptions[key]
        cal = calendars[cal_id]
        from_d = parse_date(cal["from"])
        to_d = parse_date(cal["to"])
        if day_obj < from_d or day_obj > to_d:
            return False
        if day_str in holidays:
            wd = "sun"
        else:
            wd = ["mon","tue","wed","thu","fri","sat","sun"][day_obj.weekday()]
        return wd in cal["weekdays"]
    
    def parse_hm(s):
        h, m = s.split(":")
        return int(h), int(m)
    
    def hm_to_minutes(s):
        h, m = parse_hm(s)
        return h*60+m
    
    # Determine range of service days to consider.
    # A trip departs at times from 00:00 to 29:59 on its service day.
    # The departure's actual datetime (with delay) could be up to:
    #   service_day 00:00 + up to 29:59 + delay(up to 600) minutes
    # We need expected time in (now, now+within].
    # Let's search service days from (now_dt - 2 days) to (now_dt + within_days + 2) to be safe,
    # considering delays up to 600 min (10 hours) and planned times up to 29:59.
    
    now_date = now_dt.date()
    # service day candidates: need planned time (which can span 2 calendar days) and delay
    # Let's be generous: from now_date - 3 days to now_date + (within//1440 + 3) days
    start_day = now_date - timedelta(days=3)
    end_day = now_date + timedelta(days=(within // 1440) + 3)
    
    results = []
    
    trip_by_id = {t["id"]: t for t in trips}
    
    for t in trips:
        cal_id = t["calendar"]
        first_min = hm_to_minutes(t["first"])
        last_min = hm_to_minutes(t["last"])
        every = t["every"]
        line = t["line"]
        trip_id = t["id"]
        
        # generate planned departure minutes within the service day (0 to 29:59 = 1799)
        n_departures = (last_min - first_min) // every
        departure_mins = [first_min + i*every for i in range(n_departures+1)]
        
        day = start_day
        while day <= end_day:
            day_str = day.strftime("%Y-%m-%d")
            if calendar_runs(cal_id, day_str, day):
                delay = None
                has_update = (trip_id, day_str) in updates
                if has_update:
                    delay = updates[(trip_id, day_str)]
                
                base_dt = datetime(day.year, day.month, day.day, 0, 0)
                
                for dep_min in departure_mins:
                    planned_dt = base_dt + timedelta(minutes=dep_min)
                    
                    cancelled = has_update and delay is None
                    
                    if cancelled:
                        expected_dt = None
                        compare_dt = planned_dt
                    else:
                        if has_update:
                            d = delay
                        else:
                            d = 0
                        if d < 0:
                            # early, wait at stop -> expected at planned time
                            expected_dt = planned_dt
                        else:
                            expected_dt = planned_dt + timedelta(minutes=d)
                        compare_dt = expected_dt
                    
                    # check board condition
                    if not cancelled:
                        if not (compare_dt > now_dt and compare_dt <= window_end):
                            continue
                    else:
                        # cancelled departures are all kept if... wait, need to check condition too?
                        # Re-read: "A departure is on the board if its expected time is later than now 
                        # and at most within minutes after now. A cancelled departure has no expected time,
                        # and its planned time is used instead."
                        # So cancelled departures use planned time for this check.
                        if not (compare_dt > now_dt and compare_dt <= window_end):
                            continue
                    
                    planned_str = f"{planned_dt.hour % 24:02d}:{planned_dt.minute:02d}"
                    # planned_dt could span multiple days due to dep_min up to 1799 min (~29:59)
                    # planned time of day as on a clock: just hour%24:minute
                    ph = planned_dt.hour
                    pm = planned_dt.minute
                    planned_clock = f"{ph:02d}:{pm:02d}"
                    
                    if cancelled:
                        expected_clock = None
                    else:
                        eh = expected_dt.hour
                        em = expected_dt.minute
                        expected_clock = f"{eh:02d}:{em:02d}"
                    
                    results.append({
                        "line": line,
                        "trip": trip_id,
                        "day": day_str,
                        "planned": planned_clock,
                        "expected": expected_clock,
                        "_planned_dt": planned_dt,
                        "_cancelled": cancelled,
                        "_dep_min": dep_min,
                    })
            day += timedelta(days=1)
    
    # Sort: by planned time (actual datetime), then line, then trip id, then service day
    def sort_key(r):
        return (r["_planned_dt"], r["line"], r["trip"], r["day"])
    
    results.sort(key=sort_key)
    
    # Now apply per_line filtering: keep first per_line non-cancelled per line, keep all cancelled
    count_per_line = {}
    final = []
    for r in results:
        if r["_cancelled"]:
            final.append(r)
        else:
            c = count_per_line.get(r["line"], 0)
            if c < per_line:
                final.append(r)
                count_per_line[r["line"]] = c + 1
            # else skip
    
    # Clean up output
    output = []
    for r in final:
        output.append({
            "line": r["line"],
            "trip": r["trip"],
            "day": r["day"],
            "planned": r["planned"],
            "expected": r["expected"],
        })
    
    return output
