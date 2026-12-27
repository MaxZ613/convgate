from datetime import datetime, date, timedelta

def solve(data):
    calendars = {c["id"]: c for c in data["calendars"]}
    exceptions = {}  # (cal, day) -> runs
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

    weekday_map = {0:"mon",1:"tue",2:"wed",3:"thu",4:"fri",5:"sat",6:"sun"}

    def parse_date(s):
        return datetime.strptime(s, "%Y-%m-%d").date()

    def calendar_runs(cal_id, day):
        key = (cal_id, day.isoformat())
        if key in exceptions:
            return exceptions[key]
        cal = calendars[cal_id]
        d_from = parse_date(cal["from"])
        d_to = parse_date(cal["to"])
        if day < d_from or day > d_to:
            return False
        if day.isoformat() in holidays:
            wd = "sun"
        else:
            wd = weekday_map[day.weekday()]
        return wd in cal["weekdays"]

    def parse_time(s):
        h, m = s.split(":")
        return int(h), int(m)

    # candidate service days: now could be affected by trips whose service day
    # started up to 2 days before now (since times go up to 29:59, i.e. less than 30 hours)
    # and could end up to `within` minutes after now, so service day start could be
    # as early as now - (29:59 duration) - within, roughly 2 days back is safe given max times.
    # within max 1440, times up to 29:59 (29h59m), delay up to 600 (10h). 
    # Max offset from service day start to expected time: 29:59 + 600min = 29h59+10h = ~40h
    # So a service day up to 2 days before now's date could still produce a departure now+within.
    # We'll scan service days from now.date() - 3 days to now.date() + 2 days to be safe.
    
    now_date = now_dt.date()
    day_candidates = []
    for offset in range(-3, 3):
        day_candidates.append(now_date + timedelta(days=offset))

    board_entries = []

    for trip in trips:
        trip_id = trip["id"]
        line = trip["line"]
        cal_id = trip["calendar"]
        first_h, first_m = parse_time(trip["first"])
        last_h, last_m = parse_time(trip["last"])
        first_min = first_h * 60 + first_m
        last_min = last_h * 60 + last_m
        every = trip["every"]

        for day in day_candidates:
            if not calendar_runs(cal_id, day):
                continue
            # generate departures
            t = first_min
            while t <= last_min:
                # planned datetime
                day_dt = datetime(day.year, day.month, day.day)
                planned_dt = day_dt + timedelta(minutes=t)

                upd_key = (trip_id, day.isoformat())
                delay = updates.get(upd_key, "NONE")
                
                if delay == "NONE":
                    # no update
                    expected_dt = planned_dt
                    cancelled = False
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

                if check_dt > now_dt and (check_dt - now_dt).total_seconds() <= within * 60:
                    # on board
                    planned_time_str = f"{(planned_dt.hour):02d}:{planned_dt.minute:02d}"
                    if cancelled:
                        expected_str = None
                    else:
                        expected_str = f"{(expected_dt.hour):02d}:{expected_dt.minute:02d}"
                    
                    board_entries.append({
                        "line": line,
                        "trip": trip_id,
                        "day": day.isoformat(),
                        "planned": planned_time_str,
                        "expected": expected_str,
                        "_planned_dt": planned_dt,
                        "_cancelled": cancelled,
                    })

                t += every

    # sort: planned time, then line, then trip id, then service day
    board_entries.sort(key=lambda e: (e["_planned_dt"], e["line"], e["trip"], e["day"]))

    # apply per_line limit, keeping all cancelled
    count_per_line = {}
    result = []
    for e in board_entries:
        line = e["line"]
        if e["_cancelled"]:
            result.append(e)
        else:
            c = count_per_line.get(line, 0)
            if c < per_line:
                result.append(e)
                count_per_line[line] = c + 1
            # else skip

    # Now need to re-sort? No - the order should remain as board order (already sorted)
    # but we filtered out some non-cancelled ones beyond per_line, need to keep original order
    
    final = []
    for e in result:
        final.append({
            "line": e["line"],
            "trip": e["trip"],
            "day": e["day"],
            "planned": e["planned"],
            "expected": e["expected"],
        })

    return final
