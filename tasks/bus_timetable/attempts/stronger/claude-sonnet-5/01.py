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
    now_day_str, now_time_str = now_str.split(" ")
    now_day = date.fromisoformat(now_day_str)
    nh, nm = map(int, now_time_str.split(":"))
    now_minutes_total = nh * 60 + nm  # minutes since midnight of now_day

    within = data["within"]
    per_line = data["per_line"]

    weekday_map = {"mon":0,"tue":1,"wed":2,"thu":3,"fri":4,"sat":5,"sun":6}

    def calendar_runs(cal_id, day_obj, day_str):
        key = (cal_id, day_str)
        if key in exceptions:
            return exceptions[key]
        cal = calendars[cal_id]
        from_d = date.fromisoformat(cal["from"])
        to_d = date.fromisoformat(cal["to"])
        if day_obj < from_d or day_obj > to_d:
            return False
        if day_str in holidays:
            wd = 6  # sunday
        else:
            wd = day_obj.weekday()
        wd_names = [k for k,v in weekday_map.items() if v == wd]
        wd_name = wd_names[0]
        return wd_name in cal["weekdays"]

    def parse_time(t):
        h, m = map(int, t.split(":"))
        return h * 60 + m

    # We need to consider service days in a range around now.
    # A service day's departures can span from first (>=0) to last (<=29:59 = 1799 min)
    # So absolute minute of departure (from midnight of service day) ranges 0..1799 (29:59)
    # i.e. up to 1 day + 5:59 after midnight of service day.
    # The departure's actual real time: service_day_midnight + minutes.
    # We need departures whose real time (planned or expected) could be in window
    # (now, now+within]. But board filter uses expected time; but we also need all 
    # cancelled ones (expected null) - but they only show if they'd be on board, i.e.,
    # the filtering by expected time doesn't apply to cancelled (we use planned instead).
    #
    # We need service days such that departures might fall in the relevant real-time range.
    # Real time range for consideration: from now_day - some days to now_day + some days.
    # Since delay can be up to 600 minutes (10 hours), and within up to 1440,
    # we need to search service days from (now - few days) to (now + few days) to be safe.
    #
    # Let's compute the absolute minute (since epoch reference) for now.
    # We'll represent all times as absolute minutes since a reference date (date.min used loosely)
    # but let's just use a consistent epoch: ordinal day * 1440 + minute.

    def day_to_ordinal_minutes(day_obj):
        return day_obj.toordinal() * 1440

    now_abs = day_to_ordinal_minutes(now_day) + now_minutes_total

    # search service days: we need service day S such that departure times (service day minute 0..1799)
    # plus possible delay (-60..600) could land in (now_abs, now_abs+within].
    # planned real abs time = S_abs + t, t in [0,1799]
    # expected = planned + delay (delay in [-60,600]), or planned if cancelled/no update
    # We need planned or expected in (now_abs, now_abs+within] potentially, but actually the board
    # filter is based on expected time (for non-cancelled) - cancelled are included regardless of 
    # window? Wait, re-read: "A departure is on the board if its expected time is later than now 
    # and at most within minutes after now. A cancelled departure has no expected time, and its 
    # planned time is used instead." So cancelled departures use planned time for this same check.
    # So the window check applies to all, using expected (or planned if cancelled) time.
    #
    # So we need: check_time in (now_abs, now_abs+within]
    # check_time = planned + delay (if delay present and departure not cancelled... wait delay 
    # could be used even if early - then expected = planned). If cancelled (delay is null), 
    # check_time = planned.
    # If no update at all, check_time = planned.
    # If update present with non-null delay, check_time = planned + delay.
    #
    # So check_time - planned is in [-60, 600] roughly (or 0 if no delay).
    # We want check_time in (now_abs, now_abs + within].
    # So planned in (now_abs - 600, now_abs + within + 60) roughly, to be safe let's use 
    # a margin of 700 minutes on both sides.
    
    margin = 700
    lo_abs = now_abs - margin
    hi_abs = now_abs + within + margin

    # service day S_abs ranges such that S_abs + t for t in [0,1799] intersects [lo_abs, hi_abs]
    # S_abs in [lo_abs - 1799, hi_abs]
    lo_day_abs = lo_abs - 1799
    hi_day_abs = hi_abs

    lo_day_ord = lo_day_abs // 1440 - 1
    hi_day_ord = hi_day_abs // 1440 + 1

    start_day = date.fromordinal(max(1, lo_day_ord))
    end_day = date.fromordinal(min(date(2100,1,1).toordinal(), hi_day_ord))

    results = []

    trips = data["trips"]

    cur_day = start_day
    while cur_day <= end_day:
        day_str = cur_day.isoformat()
        day_abs = day_to_ordinal_minutes(cur_day)
        for trip in trips:
            cal_id = trip["calendar"]
            if not calendar_runs(cal_id, cur_day, day_str):
                continue
            first_m = parse_time(trip["first"])
            last_m = parse_time(trip["last"])
            every = trip["every"]
            # generate departures
            n = (last_m - first_m) // every
            # check update
            upd_key = (trip["id"], day_str)
            delay = None
            has_update = upd_key in updates
            if has_update:
                delay = updates[upd_key]

            for i in range(n+1):
                planned_m = first_m + i * every
                planned_abs = day_abs + planned_m
                if has_update:
                    if delay is None:
                        expected_abs = None
                    else:
                        expected_abs = planned_abs + delay
                else:
                    expected_abs = planned_abs

                check_abs = expected_abs if expected_abs is not None else planned_abs

                if check_abs > now_abs and check_abs <= now_abs + within:
                    results.append({
                        "line": trip["line"],
                        "trip": trip["id"],
                        "day": day_str,
                        "planned_abs": planned_abs,
                        "planned_m": planned_m,
                        "expected_abs": expected_abs,
                        "cancelled": has_update and delay is None,
                    })
        cur_day += timedelta(days=1)

    def minutes_to_hhmm(m):
        m = m % 1440
        return f"{m//60:02d}:{m%60:02d}"

    # sort: by planned time (abs), then line, then trip id, then service day (earliest first)
    results.sort(key=lambda r: (r["planned_abs"], r["line"], r["trip"], r["day"]))

    # per_line filtering: keep first per_line non-cancelled per line, all cancelled kept
    kept_count = {}
    output = []
    for r in results:
        if r["cancelled"]:
            output.append(r)
        else:
            line = r["line"]
            c = kept_count.get(line, 0)
            if c < per_line:
                output.append(r)
                kept_count[line] = c + 1
            # else skip

    # Now re-sort output in board order (it should already be, since we filtered in order)
    final = []
    for r in output:
        planned_str = minutes_to_hhmm(r["planned_m"])
        if r["cancelled"]:
            expected_str = None
        else:
            exp_m = r["expected_abs"] % 1440
            expected_str = minutes_to_hhmm(exp_m)
        final.append({
            "line": r["line"],
            "trip": r["trip"],
            "day": r["day"],
            "planned": planned_str,
            "expected": expected_str,
        })

    return final
