import math

def solve(data):
    rain = data["rain"]
    off_days = set(data["off_days"])
    rain_limit = data["rain_limit"]
    rain_delay = data["rain_delay"]
    open_t = data["open"]
    close_t = data["close"]
    max_zones = data["max_zones"]
    max_flow = data["max_flow"]
    percent = data["percent"]
    minutes_per_mm = data["minutes_per_mm"]
    min_run = data["min_run"]
    zones = data["zones"]

    n_days = len(rain)

    # determine day status
    statuses = [None] * (n_days + 1)  # 1-indexed
    delay_remaining = 0
    for day in range(1, n_days + 1):
        r = rain[day - 1]
        is_off = day in off_days
        is_rain_limit_day = r >= rain_limit

        if is_off:
            statuses[day] = "off"
            # off days don't count toward delay, but rain day status still applies for triggering
            if is_rain_limit_day:
                delay_remaining = rain_delay
            continue

        if is_rain_limit_day:
            statuses[day] = "rain"
            delay_remaining = rain_delay
            continue

        if delay_remaining > 0:
            statuses[day] = "rain"
            delay_remaining -= 1
            continue

        statuses[day] = "open"

    # zone state
    # due_since: the day since which zone is due (first_due initially)
    # last_watered_day: None initially
    due_since = {}
    last_watered_day = {}
    for z in zones:
        due_since[z["name"]] = z["first_due"]
        last_watered_day[z["name"]] = None

    zone_by_name = {z["name"]: z for z in zones}
    zone_order = {z["name"]: i for i, z in enumerate(zones)}

    results = []

    for day in range(1, n_days + 1):
        status = statuses[day]
        if status != "open":
            results.append({
                "day": day,
                "status": status,
                "runs": [],
                "skipped": [],
                "put_off": []
            })
            continue

        # find due zones
        due_zones = [z["name"] for z in zones if due_since[z["name"]] <= day]

        # compute run time for each due zone
        run_times = {}
        for name in due_zones:
            z = zone_by_name[name]
            base = math.ceil(percent * z["minutes"] / 100)
            if not z["covered"]:
                lw = last_watered_day[name]
                if lw is None:
                    rain_sum = sum(rain[0:day])  # day 1 to day inclusive, index 0 to day-1
                else:
                    # rain from day after lw to day inclusive
                    rain_sum = sum(rain[lw:day])  # index lw (day lw+1) to day-1 (day)
                base -= minutes_per_mm * rain_sum
            run_times[name] = base

        skipped = []
        to_place = []
        for name in due_zones:
            rt = run_times[name]
            if rt < min_run:
                skipped.append(name)
                # counts as watered
                last_watered_day[name] = day
                interval = zone_by_name[name]["interval"]
                due_since[name] = day + interval
            else:
                to_place.append(name)

        # order skipped by zones order
        skipped.sort(key=lambda n: zone_order[n])

        # order to_place: by due_since asc, then run_time desc, then zones order
        to_place.sort(key=lambda n: (due_since[n], -run_times[n], zone_order[n]))

        # now place zones
        runs = []  # list of dicts with zone, start, end
        put_off = []

        # track for placed zones only (that ran), used for max_zones/max_flow constraints
        # placed_runs: list of (start, end, flow)
        placed_runs = []

        day_zone_start_times = []  # track start times of zones already placed this day (not put off)

        for name in to_place:
            z = zone_by_name[name]
            rt = run_times[name]
            flow = z["flow"]

            # earliest start: not before open_t, not before start of any zone already placed that day
            earliest = open_t
            if day_zone_start_times:
                earliest = max(earliest, max(day_zone_start_times))

            # find earliest time >= earliest such that running [t, t+rt) satisfies constraints
            # candidate times: earliest, and end times of placed_runs that are >= earliest
            candidates = set()
            candidates.add(earliest)
            for (s, e, f) in placed_runs:
                if e >= earliest:
                    candidates.add(e)
            candidates = sorted(candidates)

            found_start = None
            for t in candidates:
                t_end = t + rt
                if t_end > close_t:
                    continue
                # check constraints throughout [t, t_end)
                # check count and flow at all relevant time points
                # relevant points: t, and start/end points of placed_runs within [t, t_end)
                check_points = set()
                check_points.add(t)
                for (s, e, f) in placed_runs:
                    if t <= s < t_end:
                        check_points.add(s)
                    if t <= e < t_end:
                        check_points.add(e)
                ok = True
                for cp in check_points:
                    count = 1  # this zone
                    flow_sum = flow
                    for (s, e, f) in placed_runs:
                        if s <= cp < e:
                            count += 1
                            flow_sum += f
                    if count > max_zones or flow_sum > max_flow:
                        ok = False
                        break
                if ok:
                    found_start = t
                    break

            if found_start is None:
                # try all possible start times? candidates might not be exhaustive
                # Let's be more thorough: generate all candidate start times from earliest to close_t
                # using event points (start/end of placed_runs) >= earliest
                event_points = set()
                event_points.add(earliest)
                for (s, e, f) in placed_runs:
                    if s >= earliest:
                        event_points.add(s)
                    if e >= earliest:
                        event_points.add(e)
                event_points = sorted(event_points)
                for t in event_points:
                    t_end = t + rt
                    if t_end > close_t:
                        continue
                    check_points = set()
                    check_points.add(t)
                    for (s, e, f) in placed_runs:
                        if t <= s < t_end:
                            check_points.add(s)
                        if t <= e < t_end:
                            check_points.add(e)
                    ok = True
                    for cp in check_points:
                        count = 1
                        flow_sum = flow
                        for (s, e, f) in placed_runs:
                            if s <= cp < e:
                                count += 1
                                flow_sum += f
                        if count > max_zones or flow_sum > max_flow:
                            ok = False
                            break
                    if ok:
                        found_start = t
                        break

            if found_start is None:
                # put off
                put_off.append(name)
                # stays due - due_since unchanged
                continue

            t_end = found_start + rt
            runs.append({"zone": name, "start": found_start, "end": t_end})
            placed_runs.append((found_start, t_end, flow))
            day_zone_start_times.append(found_start)

            # update zone state
            last_watered_day[name] = day
            interval = zone_by_name[name]["interval"]
            due_since[name] = day + interval

        results.append({
            "day": day,
            "status": "open",
            "runs": runs,
            "skipped": skipped,
            "put_off": put_off
        })

    return results
