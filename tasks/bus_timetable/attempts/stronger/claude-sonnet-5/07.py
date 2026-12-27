from datetime import date, datetime, timedelta

def solve(data):
    calendars = {c["id"]: c for c in data["calendars"]}
    exceptions = {}  # (cal, day) -> runs
    for e in data["exceptions"]:
        exceptions[(e["calendar"], e["day"])] = e["runs"]
    holidays = set(data["holidays"])
    updates = {}  # (trip, day) -> delay or None
    for u in data["updates"]:
        updates[(u["trip"], u["day"])] = u["delay"]

    now_str = data["now"]
    now_dt = datetime.strptime(now_str, "%Y-%m-%d %H:%M")
    within = data["within"]
    per_line = data["per_line"]

    weekday_map = {"mon":0,"tue":1,"wed":2,"thu":3,"fri":4,"sat":5,"sun":6}

    def parse_date(s):
        return datetime.strptime(s, "%Y-%m-%d").date()

    cal_info = {}
    for cid, c in calendars.items():
        wdays = set(weekday_map[w] for w in c["weekdays"])
        from_d = parse_date(c["from"])
        to_d = parse_date(c["to"])
        cal_info[cid] = (wdays, from_d, to_d)

    def calendar_runs(cal_id, day_str):
        key = (cal_id, day_str)
        if key in exceptions:
            return exceptions[key]
        wdays, from_d, to_d = cal_info[cal_id]
        d = parse_date(day_str)
        if d < from_d or d > to_d:
            return False
        if day_str in holidays:
            wd = 6  # sunday
        else:
            wd = d.weekday()
        return wd in wdays

    # window: now_dt to now_dt + within minutes (exclusive of now, inclusive of within)
    window_start = now_dt
    window_end = now_dt + timedelta(minutes=within)

    # For each trip, need to figure out which service days could produce departures in the window.
    # Service day times go from 00:00 to 29:59 (next day up to 05:59 effectively, but could be up to 29:59 which is next day 05:59)
    # A service day's time range covers [service_day 00:00, service_day+1 05:59]
    # We need service days such that some departure time (in real datetime) falls in [window_start, window_end]
    # The departure's clock time (service day + minutes from midnight) must map to real time in window.
    # Real time = service_day_date + timedelta(minutes=clock_minutes) [since service day starts at day 00:00]
    # clock_minutes ranges from 0 to 29*60+59 = 1799
    # So the real time range for a service day is [day 00:00, day 00:00 + 1799 min] = [day, day+1 05:59]
    
    # We need to find candidate days. The window could span a few days before now and some after.
    # Service day's possible real time range: from day T, min real time = T, max real time = T + 1799 min (~29h59m)
    # We also need to add delay (up to 600 minutes) for expected time, but for cancelled, only planned time matters,
    # and cancelled ones aren't filtered by expected... wait, re-check: "board is on the board if expected time later than now and within..."
    # Cancelled departure has no expected time, planned time is used instead for that check.
    
    # So for filtering, effective time = planned_time if cancelled else planned_time+delay
    # delay can be up to 600 (10 hours) or negative down to -60.
    
    # To find candidate service days, consider days from (window_start - some buffer) to (window_end + some buffer)
    # Let's just scan a window of days around now, several days back and forward to cover:
    # - service day could be a few days before now_dt.date() because of 29:59 range (up to ~1.25 days) plus delay up to 600 min (10h)
    # - service day could be after now_dt.date() if within is large (up to 1440 min = 1 day), plus service day start could be up to window_end's date plus a bit.
    
    # Let's compute a safe range: from window_start.date() - 3 days to window_end.date() + 3 days
    start_scan = (window_start.date() - timedelta(days=4))
    end_scan = (window_end.date() + timedelta(days=4))
    
    results = []
    
    trips = data["trips"]
    
    d = start_scan
    all_days = []
    while d <= end_scan:
        all_days.append(d.strftime("%Y-%m-%d"))
        d += timedelta(days=1)
    
    for trip in trips:
        tid = trip["id"]
        line = trip["line"]
        cal_id = trip["calendar"]
        first_str = trip["first"]
        last_str = trip["last"]
        every = trip["every"]
        
        def parse_time(t):
            h, m = t.split(":")
            return int(h)*60 + int(m)
        
        first_min = parse_time(first_str)
        last_min = parse_time(last_str)
        
        # generate departure minutes
        dep_minutes = []
        cur = first_min
        while cur <= last_min:
            dep_minutes.append(cur)
            cur += every
        
        for day_str in all_days:
            if not calendar_runs(cal_id, day_str):
                continue
            day_date = parse_date(day_str)
            upd_key = (tid, day_str)
            delay = updates.get(upd_key, "NONE")  # NONE means no update
            
            for dm in dep_minutes:
                planned_dt = datetime.combine(day_date, datetime.min.time()) + timedelta(minutes=dm)
                
                if upd_key not in updates:
                    expected_dt = planned_dt
                    cancelled = False
                else:
                    dl = updates[upd_key]
                    if dl is None:
                        cancelled = True
                        expected_dt = None
                    else:
                        cancelled = False
                        if dl < 0:
                            expected_dt = planned_dt
                        else:
                            expected_dt = planned_dt + timedelta(minutes=dl)
                
                check_dt = planned_dt if cancelled else expected_dt
                
                if check_dt > window_start and check_dt <= window_end:
                    # on the board candidate
                    planned_clock_min = dm % 1440
                    planned_h = planned_clock_min // 60
                    planned_m = planned_clock_min % 60
                    planned_str = f"{planned_h:02d}:{planned_m:02d}"
                    
                    if cancelled:
                        expected_str = None
                    else:
                        # expected time as clock time (HH:MM) - need to compute from expected_dt's time of day
                        exp_h = expected_dt.hour
                        exp_m = expected_dt.minute
                        expected_str = f"{exp_h:02d}:{exp_m:02d}"
                    
                    results.append({
                        "line": line,
                        "trip": tid,
                        "day": day_str,
                        "planned": planned_str,
                        "expected": expected_str,
                        "_planned_dt": planned_dt,
                        "_cancelled": cancelled,
                    })
    
    # sort by planned time, then line, then trip id, then service day
    results.sort(key=lambda r: (r["_planned_dt"], r["line"], r["trip"], r["day"]))
    
    # apply per_line filter
    line_counts = {}
    final = []
    for r in results:
        line = r["line"]
        if r["_cancelled"]:
            final.append(r)
        else:
            cnt = line_counts.get(line, 0)
            if cnt < per_line:
                final.append(r)
                line_counts[line] = cnt + 1
            # else: drop it, doesn't count further
    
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
