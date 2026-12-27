from datetime import date, datetime, timedelta

def solve(data):
    calendars = {c["id"]: c for c in data["calendars"]}
    exceptions = {}
    for e in data["exceptions"]:
        exceptions[(e["calendar"], e["day"])] = e["runs"]
    holidays = set(data["holidays"])

    wd_map = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

    def parse_date(s):
        y, m, d = map(int, s.split("-"))
        return date(y, m, d)

    def calendar_runs(cal_id, d):
        key = (cal_id, d.isoformat())
        if key in exceptions:
            return exceptions[key]
        cal = calendars[cal_id]
        from_d = parse_date(cal["from"])
        to_d = parse_date(cal["to"])
        if d < from_d or d > to_d:
            return False
        if d.isoformat() in holidays:
            weekday_name = "sun"
        else:
            weekday_name = wd_map[d.weekday()]
        return weekday_name in cal["weekdays"]

    now_str = data["now"]
    now_date_s, now_time_s = now_str.split(" ")
    now_date = parse_date(now_date_s)
    nh, nm = map(int, now_time_s.split(":"))
    now_dt = datetime(now_date.year, now_date.month, now_date.day) + timedelta(hours=nh, minutes=nm)

    within = data["within"]
    per_line = data["per_line"]

    window_end = now_dt + timedelta(minutes=within)

    # Build updates lookup: (trip_id, day) -> delay or null
    updates = {}
    for u in data["updates"]:
        updates[(u["trip"], u["day"])] = u["delay"]

    trips = data["trips"]

    # Determine relevant date range for service days
    # A service day's departures can span up to 29:59, so a service day could affect expected times
    # up to 2 days from now_dt in principle, but let's scan a reasonable range.
    # We need service days such that some departure time (planned or with delay) could fall in
    # (now_dt, window_end].
    # delay can be up to 600 minutes = 10 hours. Service day times go up to 29:59 (29h59m).
    # So max offset from start of service day is 29*60+59 + 600 minutes.
    # We need start_of_service_day + offset_minutes in (now_dt, window_end]
    # offset_minutes >= 0 (planned) but could be negative delay too (down to -60).
    # So service day start must be within roughly:
    #   lower bound: window_end - (29*60+59+600) minutes could be the earliest relevant start
    #   upper bound: now_dt (since offset_minutes >= -60, start + offset <= window_end means start <= window_end+60)
    # Let's be generous and scan a range of service days around now.

    max_offset_minutes = 29 * 60 + 59 + 600  # planned up to 29:59 plus max delay 600
    min_offset_minutes = -60  # max early delay

    earliest_start = window_end - timedelta(minutes=max_offset_minutes)
    latest_start = window_end - timedelta(minutes=min_offset_minutes)

    start_day = earliest_start.date() - timedelta(days=1)
    end_day = latest_start.date() + timedelta(days=1)

    results = []

    cur_day = start_day
    while cur_day <= end_day:
        day_str = cur_day.isoformat()
        service_day_start = datetime(cur_day.year, cur_day.month, cur_day.day)
        for trip in trips:
            cal_id = trip["calendar"]
            if not calendar_runs(cal_id, cur_day):
                continue
            first_h, first_m = map(int, trip["first"].split(":"))
            last_h, last_m = map(int, trip["last"].split(":"))
            first_min = first_h * 60 + first_m
            last_min = last_h * 60 + last_m
            every = trip["every"]

            # generate departures
            n = 0
            while True:
                planned_min = first_min + n * every
                if planned_min > last_min:
                    break
                n += 1

                planned_dt = service_day_start + timedelta(minutes=planned_min)

                update_key = (trip["id"], day_str)
                delay = updates.get(update_key, None)
                has_update = update_key in updates

                cancelled = has_update and delay is None

                if cancelled:
                    expected_dt = None
                else:
                    if has_update:
                        d = delay
                        if d < 0:
                            # early, wait at stop -> expected at planned time
                            expected_dt = planned_dt
                        else:
                            expected_dt = planned_dt + timedelta(minutes=d)
                    else:
                        expected_dt = planned_dt

                # determine time used for board filter
                if cancelled:
                    filter_dt = planned_dt
                else:
                    filter_dt = expected_dt

                if filter_dt > now_dt and filter_dt <= window_end:
                    results.append({
                        "line": trip["line"],
                        "trip_id": trip["id"],
                        "day": day_str,
                        "planned_dt": planned_dt,
                        "expected_dt": expected_dt,
                        "cancelled": cancelled,
                    })

        cur_day += timedelta(days=1)

    # Sort by planned time, then line, then trip id, then service day
    def sort_key(r):
        return (r["planned_dt"], r["line"], r["trip_id"], r["day"])

    results.sort(key=sort_key)

    # Apply per_line limit, keeping all cancelled
    counts = {}
    final = []
    for r in results:
        line = r["line"]
        if r["cancelled"]:
            final.append(r)
        else:
            c = counts.get(line, 0)
            if c < per_line:
                final.append(r)
                counts[line] = c + 1
            # else dropped

    # Need to re-sort? No - we filtered in order, order preserved since we iterated in sorted order
    # But need final output order == board order (same as results order since we just filtered)

    output = []
    for r in final:
        planned_tod = r["planned_dt"].strftime("%H:%M")
        if r["cancelled"]:
            expected_str = None
        else:
            expected_str = r["expected_dt"].strftime("%H:%M")
        output.append({
            "line": r["line"],
            "trip": r["trip_id"],
            "day": r["day"],
            "planned": planned_tod,
            "expected": expected_str,
        })

    return output
