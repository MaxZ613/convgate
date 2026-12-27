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

    window_start = now_dt
    window_end = now_dt + timedelta(minutes=within)

    weekday_map = {"mon":0, "tue":1, "wed":2, "thu":3, "fri":4, "sat":5, "sun":6}

    def cal_runs(cal_id, day_str):
        key = (cal_id, day_str)
        if key in exceptions:
            return exceptions[key]
        cal = calendars[cal_id]
        d = date.fromisoformat(day_str)
        from_d = date.fromisoformat(cal["from"])
        to_d = date.fromisoformat(cal["to"])
        if d < from_d or d > to_d:
            return False
        if day_str in holidays:
            wd = "sun"
        else:
            wd = ["mon","tue","wed","thu","fri","sat","sun"][d.weekday()]
        return wd in cal["weekdays"]

    # Determine range of service days to check.
    # A departure's expected time must be in (now, now+within].
    # Planned time ranges 00:00 to 29:59 past service day start.
    # Delay can be up to 600 minutes (10 hours) early as low as -60.
    # So service day candidates: from (window_start - 2 days) to (window_end + 1 day) roughly.
    # Let's be generous: service day can start up to 30 hours before window_end,
    # and expected = planned + delay, planned up to 29:59 after day start,
    # delay in [-60, 600].
    # So day_start <= expected_time <= day_start + 29:59 + 600min
    # We need day_start such that day_start*  <= window_end and day_start + 29*60+59+600 >= window_start
    
    earliest_day = (window_start - timedelta(minutes=29*60+59+600+1)).date()
    latest_day = (window_end).date()  # day_start can't be after window_end for any departure to be in range (since planned >=0)
    # but to be safe add a day buffer
    earliest_day -= timedelta(days=1)
    latest_day += timedelta(days=1)

    results = []

    trips = data["trips"]

    d = earliest_day
    while d <= latest_day:
        day_str = d.isoformat()
        for trip in trips:
            cal_id = trip["calendar"]
            if not cal_runs(cal_id, day_str):
                continue
            first = trip["first"]
            last = trip["last"]
            every = trip["every"]
            fh, fm = map(int, first.split(":"))
            lh, lm = map(int, last.split(":"))
            first_min = fh*60+fm
            last_min = lh*60+lm
            # generate departures
            n = 0
            cur = first_min
            while cur <= last_min:
                planned_min = cur
                # planned datetime
                day_start_dt = datetime.combine(d, datetime.min.time())
                planned_dt = day_start_dt + timedelta(minutes=planned_min)
                
                key = (trip["id"], day_str)
                cancelled = False
                delay = None
                if key in updates:
                    delay = updates[key]
                    if delay is None:
                        cancelled = True
                
                if cancelled:
                    expected_dt = None
                else:
                    if delay is not None and delay > 0:
                        expected_dt = planned_dt + timedelta(minutes=delay)
                    else:
                        expected_dt = planned_dt
                
                # determine if on board
                check_dt = expected_dt if expected_dt is not None else planned_dt
                on_board = (check_dt > window_start) and (check_dt <= window_end)
                
                if on_board:
                    planned_time_of_day = planned_dt.time()
                    planned_str = planned_time_of_day.strftime("%H:%M")
                    if expected_dt is not None:
                        expected_str = expected_dt.time().strftime("%H:%M")
                    else:
                        expected_str = None
                    
                    results.append({
                        "line": trip["line"],
                        "trip": trip["id"],
                        "day": day_str,
                        "planned": planned_str,
                        "expected": expected_str,
                        "_planned_min": planned_min,
                        "_planned_dt": planned_dt,
                        "_cancelled": cancelled,
                        "_day": day_str,
                    })
                
                cur += every
                n += 1
        d += timedelta(days=1)

    # sort by planned time (datetime), then line, then trip id, then service day
    results.sort(key=lambda r: (r["_planned_dt"], r["line"], r["trip"], r["_day"]))

    # apply per_line limit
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
            # else skip (not on board)

    # clean up output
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
