from datetime import date, datetime, timedelta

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

    now = datetime.strptime(data["now"], "%Y-%m-%d %H:%M")
    within = data["within"]
    per_line = data["per_line"]

    wd_map = ["mon","tue","wed","thu","fri","sat","sun"]

    def calendar_runs(cal_id, d: date):
        ds = d.strftime("%Y-%m-%d")
        key = (cal_id, ds)
        if key in exceptions:
            return exceptions[key]
        cal = calendars[cal_id]
        from_d = datetime.strptime(cal["from"], "%Y-%m-%d").date()
        to_d = datetime.strptime(cal["to"], "%Y-%m-%d").date()
        if d < from_d or d > to_d:
            return False
        if ds in holidays:
            wd = "sun"
        else:
            wd = wd_map[d.weekday()]
        return wd in cal["weekdays"]

    # window: now < expected_time <= now + within
    window_end = now + timedelta(minutes=within)

    # Determine range of service days to consider.
    # A service day's departures (planned) can span times 00:00 to 29:59 (i.e. next day up to 05:59)
    # Expected time = planned + delay (delay can be up to 600 minutes = 10 hours, or negative up to -60)
    # We need days such that some departure's expected time could fall in (now, window_end]
    
    # Let's just scan a reasonable range of days around now.
    # planned time range per service day: 0 to 29:59 => up to day+1 05:59
    # delay range: -60 to 600
    # So expected time relative to service day start: from -60 min to (29*60+59+600) min
    # We need service_day_start + offset in (now, window_end]
    # offset ranges roughly -60 to 2339 minutes (about 39 hours)
    
    # To be safe, scan service days from (now - 3 days) to (window_end + 3 days)
    start_day = (now - timedelta(days=3)).date()
    end_day = (window_end + timedelta(days=3)).date()

    results = []

    cur = start_day
    while cur <= end_day:
        for trip in trips:
            cal_id = trip["calendar"]
            if not calendar_runs(cal_id, cur):
                continue
            first = trip["first"]
            last = trip["last"]
            every = trip["every"]
            fh, fm = map(int, first.split(":"))
            lh, lm = map(int, last.split(":"))
            first_min = fh*60+fm
            last_min = lh*60+lm
            if first_min > last_min:
                continue
            # departures: first_min, first_min+every, ... <= last_min
            n = (last_min - first_min) // every
            day_str = cur.strftime("%Y-%m-%d")
            service_day_start = datetime(cur.year, cur.month, cur.day)
            for i in range(n+1):
                planned_min = first_min + i*every
                planned_dt = service_day_start + timedelta(minutes=planned_min)
                # planned time of day as HH:MM (mod 24h) for output
                planned_clock_min = planned_min % (24*60)
                ph = planned_clock_min // 60
                pm = planned_clock_min % 60
                planned_str = f"{ph:02d}:{pm:02d}"
                
                key = (trip["id"], day_str)
                if key in updates:
                    delay = updates[key]
                else:
                    delay = 0  # no update means expected = planned
                
                if delay is None:
                    # cancelled
                    cancelled = True
                    expected_dt = None
                    expected_str = None
                else:
                    cancelled = False
                    eff_delay = delay if delay > 0 else 0  # early waits at planned time
                    expected_dt = planned_dt + timedelta(minutes=eff_delay)
                    expected_clock_min = (planned_min + eff_delay) % (24*60)
                    eh = expected_clock_min // 60
                    em = expected_clock_min % 60
                    expected_str = f"{eh:02d}:{em:02d}"
                
                if cancelled:
                    # check: "planned time is used instead" for the window check
                    check_dt = planned_dt
                else:
                    check_dt = expected_dt
                
                if check_dt > now and check_dt <= window_end:
                    results.append({
                        "line": trip["line"],
                        "trip": trip["id"],
                        "day": day_str,
                        "planned": planned_str,
                        "expected": expected_str,
                        "_planned_dt": planned_dt,
                        "_cancelled": cancelled,
                    })
        cur += timedelta(days=1)

    # sort by planned time, then line, then trip id, then service day
    results.sort(key=lambda r: (r["_planned_dt"], r["line"], r["trip"], r["day"]))

    # apply per_line limit, excluding cancelled from count
    counts = {}
    final = []
    for r in results:
        line = r["line"]
        if r["_cancelled"]:
            final.append(r)
        else:
            c = counts.get(line, 0)
            if c < per_line:
                final.append(r)
                counts[line] = c + 1
            # else dropped

    out = []
    for r in final:
        out.append({
            "line": r["line"],
            "trip": r["trip"],
            "day": r["day"],
            "planned": r["planned"],
            "expected": r["expected"],
        })
    return out
