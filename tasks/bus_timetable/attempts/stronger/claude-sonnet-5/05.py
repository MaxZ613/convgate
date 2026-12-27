from datetime import datetime, timedelta, date

def solve(data):
    calendars = {c["id"]: c for c in data["calendars"]}
    exceptions = {}
    for e in data["exceptions"]:
        exceptions[(e["calendar"], e["day"])] = e["runs"]
    holidays = set(data["holidays"])
    trips = data["trips"]
    updates = {}
    for u in data["updates"]:
        updates[(u["trip"], u["day"])] = u["delay"]

    now = datetime.strptime(data["now"], "%Y-%m-%d %H:%M")
    within = data["within"]
    per_line = data["per_line"]

    weekday_map = {"mon":0,"tue":1,"wed":2,"thu":3,"fri":4,"sat":5,"sun":6}

    def parse_date(s):
        return datetime.strptime(s, "%Y-%m-%d").date()

    def calendar_runs(cal_id, d):
        key = (cal_id, d.isoformat())
        if key in exceptions:
            return exceptions[key]
        cal = calendars[cal_id]
        dfrom = parse_date(cal["from"])
        dto = parse_date(cal["to"])
        if d < dfrom or d > dto:
            return False
        if d.isoformat() in holidays:
            wd = 6  # sunday
        else:
            wd = d.weekday()
        wd_names = [k for k,v in weekday_map.items() if v == wd]
        wd_name = wd_names[0]
        return wd_name in cal["weekdays"]

    def parse_hm(s):
        h, m = s.split(":")
        return int(h), int(m)

    # window: now < expected <= now + within
    window_end = now + timedelta(minutes=within)

    # We need to consider service days that could produce departures in [now, window_end]
    # A service day d has times from 00:00 to 29:59 (i.e. up to day+1 05:59)
    # planned departure time on day d, at time t (in minutes from midnight of d, 0..1799)
    # actual datetime = d's midnight + t minutes
    # delay can be from -60 to 600, so expected could shift by up to 600 minutes forward or 60 back
    # We need planned datetime - 60 <= window_end (for delay could make it earlier... but wait early still planned time)
    # Actually expected = planned if no update or early; if delay positive, expected = planned+delay
    # cancelled -> use planned time instead for filtering? "A cancelled departure has no expected time, and its planned
    # time is used instead." So for filtering the board (expected time condition), cancelled departures use planned time.
    
    # So the determining time for board membership is: 
    #   if cancelled: planned time
    #   else: expected time (planned + delay if delay>0 else planned)
    
    # We need to search service days such that planned time could be in a range that after adding max delay (600)
    # could fall into window, or without delay in window.
    # The determining time (call it "check_time") must satisfy: now < check_time <= window_end
    # check_time = planned + max(delay,0) if not cancelled, or planned if cancelled.
    # So check_time ranges between planned (delay<=0 or cancelled) and planned+600 (delay up to 600).
    # For check_time to be in (now, window_end], planned must be in (now - 600, window_end]
    # So we search planned times in that range.

    search_start = now - timedelta(minutes=600)
    search_end = window_end

    # service days to consider: from search_start.date() - 1 (since service day's times can extend into next day)
    # to search_end.date() + 1 (safety)
    start_day = search_start.date() - timedelta(days=2)
    end_day = search_end.date() + timedelta(days=1)

    results = []

    for trip in trips:
        cal_id = trip["calendar"]
        line = trip["line"]
        trip_id = trip["id"]
        fh, fm = parse_hm(trip["first"])
        lh, lm = parse_hm(trip["last"])
        first_min = fh*60+fm
        last_min = lh*60+lm
        every = trip["every"]

        # list of departure times (minutes from midnight of service day)
        dep_times = []
        t = first_min
        while t <= last_min:
            dep_times.append(t)
            t += every

        d = start_day
        while d <= end_day:
            if calendar_runs(cal_id, d):
                day_str = d.isoformat()
                delay = None
                has_update = (trip_id, day_str) in updates
                if has_update:
                    delay = updates[(trip_id, day_str)]
                
                day_midnight = datetime.combine(d, datetime.min.time())
                
                for dep_min in dep_times:
                    planned_dt = day_midnight + timedelta(minutes=dep_min)
                    
                    if planned_dt < search_start or planned_dt > search_end:
                        continue
                    
                    cancelled = has_update and delay is None
                    
                    if cancelled:
                        check_time = planned_dt
                        expected_dt = None
                    else:
                        if has_update and delay > 0:
                            expected_dt = planned_dt + timedelta(minutes=delay)
                        else:
                            expected_dt = planned_dt
                        check_time = expected_dt
                    
                    if check_time > now and check_time <= window_end:
                        planned_hm = planned_dt.strftime("%H:%M")
                        expected_hm = expected_dt.strftime("%H:%M") if expected_dt is not None else None
                        results.append({
                            "line": line,
                            "trip": trip_id,
                            "day": day_str,
                            "planned_dt": planned_dt,
                            "expected": expected_hm,
                            "planned": planned_hm,
                            "cancelled": cancelled,
                        })
            d += timedelta(days=1)

    # sort by planned time, then line, then trip id, then service day
    results.sort(key=lambda r: (r["planned_dt"], r["line"], r["trip"], r["day"]))

    # apply per_line limit, keeping all cancelled
    line_counts = {}
    final = []
    for r in results:
        if r["cancelled"]:
            final.append(r)
        else:
            cnt = line_counts.get(r["line"], 0)
            if cnt < per_line:
                final.append(r)
                line_counts[r["line"]] = cnt + 1

    # re-sort final in board order (same order as results order, which is already sorted)
    # since we filtered in order, final preserves sorted order already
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
