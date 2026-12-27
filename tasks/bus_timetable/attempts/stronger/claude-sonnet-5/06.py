from datetime import datetime, timedelta, date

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

    now = datetime.strptime(data["now"], "%Y-%m-%d %H:%M")
    within = data["within"]
    per_line = data["per_line"]

    weekday_names = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

    def calendar_runs(cal_id, day_str, day_date):
        key = (cal_id, day_str)
        if key in exceptions:
            return exceptions[key]
        cal = calendars[cal_id]
        from_d = datetime.strptime(cal["from"], "%Y-%m-%d").date()
        to_d = datetime.strptime(cal["to"], "%Y-%m-%d").date()
        if not (from_d <= day_date <= to_d):
            return False
        if day_str in holidays:
            wd = "sun"
        else:
            wd = weekday_names[day_date.weekday()]
        return wd in cal["weekdays"]

    window_end = now + timedelta(minutes=within)

    # For each trip, we need to find service days where departures might fall
    # within (now, window_end]. Since times can go up to 29:59, a service day's
    # departures can span into the next calendar day.
    # We need to check service days from (now.date() - 1 day) up to window_end.date()
    # to be safe, since a departure's expected time could shift by delay up to 600 min (10h)
    # and planned time already up to 29:59.
    
    start_check = now.date() - timedelta(days=2)
    end_check = window_end.date() + timedelta(days=1)

    board_entries = []

    for trip in trips:
        cal_id = trip["calendar"]
        line = trip["line"]
        trip_id = trip["id"]
        first_h, first_m = map(int, trip["first"].split(":"))
        last_h, last_m = map(int, trip["last"].split(":"))
        first_min = first_h * 60 + first_m
        last_min = last_h * 60 + last_m
        every = trip["every"]

        # iterate candidate service days
        d = start_check
        while d <= end_check:
            day_str = d.strftime("%Y-%m-%d")
            if calendar_runs(cal_id, day_str, d):
                # generate departures
                t = first_min
                while t <= last_min:
                    planned_dt = datetime(d.year, d.month, d.day) + timedelta(minutes=t)
                    # check update
                    key = (trip_id, day_str)
                    delay = updates.get(key, "NOUPDATE")
                    if delay == "NOUPDATE":
                        # no update
                        cancelled = False
                        expected_dt = planned_dt
                    elif delay is None:
                        cancelled = True
                        expected_dt = None
                    else:
                        cancelled = False
                        if delay < 0:
                            expected_dt = planned_dt
                        else:
                            expected_dt = planned_dt + timedelta(minutes=delay)

                    if cancelled:
                        check_dt = planned_dt
                    else:
                        check_dt = expected_dt

                    if check_dt > now and check_dt <= window_end:
                        board_entries.append({
                            "line": line,
                            "trip_id": trip_id,
                            "day": day_str,
                            "day_date": d,
                            "planned_dt": planned_dt,
                            "expected_dt": expected_dt,
                            "cancelled": cancelled,
                        })
                    t += every
            d += timedelta(days=1)

    # sort: planned time, then line, then trip id, then service day
    def sort_key(e):
        return (e["planned_dt"], e["line"], e["trip_id"], e["day_date"])

    board_entries.sort(key=sort_key)

    # apply per_line filter
    line_counts = {}
    result = []
    for e in board_entries:
        line = e["line"]
        if e["cancelled"]:
            keep = True
        else:
            cnt = line_counts.get(line, 0)
            if cnt < per_line:
                keep = True
                line_counts[line] = cnt + 1
            else:
                keep = False
        if keep:
            planned_str = (datetime(2000,1,1) + timedelta(minutes=(e["planned_dt"].hour*60+e["planned_dt"].minute))).strftime("%H:%M")
            # actually just format hour:minute from planned_dt directly
            planned_str = e["planned_dt"].strftime("%H:%M")
            if e["expected_dt"] is None:
                expected_str = None
            else:
                expected_str = e["expected_dt"].strftime("%H:%M")
            result.append({
                "line": e["line"],
                "trip": e["trip_id"],
                "day": e["day"],
                "planned": planned_str,
                "expected": expected_str,
            })

    return result
